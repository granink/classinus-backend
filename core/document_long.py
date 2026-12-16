"""Mode « long document » (17/12/2026) : Word, PDF et Markdown de plusieurs dizaines de pages.

Pourquoi : l'IA du chat écrit un document en morceaux d'environ 3 pages, avec au plus 50 actions par message,
et personne ne comptait les pages. Un document de 100 pages ne passait pas. Ici l'IA du chat ne prépare que le
PLAN (chapitres, pages visées, consignes). C'est ce module, côté serveur, qui fait rédiger les chapitres un par
un par un modèle d'écriture, compte les pages du fichier réel, complète ce qui manque, puis assemble le fichier.

Fonctionnement en reprises : un appel travaille environ `duree_appel_secondes` (au moins une étape) puis rend la main avec
l'avancement ("chapitre 4 sur 12"). L'état (plan, texte déjà écrit) est gardé dans le stockage sous
documents-longs/<id>.json : l'IA rappelle l'outil avec reprise_id jusqu'à la livraison. Rien ne se perd si un
appel est interrompu, et le contexte de l'IA du chat ne grossit pas (elle ne voit que l'avancement).

Modèle d'écriture : variable d'environnement CLASSINUS_MODELE_DOCUMENT_LONG (identifiant d'un modèle du
catalogue). Sans elle : le modèle Groq principal (GROQ_PRIMARY).
"""
import json
import logging
import math
import os
import re
import time
import uuid

from core import stockage_r2
from core.generation_documents import BUCKET

PARAMETRES = {
    "dossier": "documents-longs",
    "formats": ["word", "pdf", "markdown"],
    "chapitres_max": 40,
    "pages_chapitre_max": 25,
    "pages_total_max": 300,
    "mots_par_page": {"word": 450, "pdf": 380, "markdown": 450},
    "duree_appel_secondes": 200,
    "mots_max_par_reponse": 1300,
    "reponses_max_par_chapitre": 12,
    "part_cible_atteinte": 0.95,
    "part_cible_minimale_si_fin": 0.75,
    "part_pages_acceptee": 0.92,
    "extensions_max": 2,
    "contexte_precedent_caracteres": 900,
    "contexte_courant_caracteres": 1800,
    "marqueur_fin": "<<FIN>>",
    "saut_de_page_entre_chapitres": True,
    "source_max_caracteres": 3_000_000,
}

_RE_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


# --- Rédaction -------------------------------------------------------------------------------------------

def ecrire_texte(systeme: str, consigne: str) -> str:
    """Un appel au modèle d'écriture. Renvoie le texte (markdown). Point d'entrée remplaçable dans les tests."""
    modele = os.environ.get("CLASSINUS_MODELE_DOCUMENT_LONG", "").strip()
    if modele:
        from core.fournisseurs_llm import generer_reponse_premium

        morceaux = generer_reponse_premium(modele, systeme, [{"role": "user", "content": consigne}])
        return "".join(m for m in morceaux if isinstance(m, str)).strip()
    from groq import Groq

    from constantes_agent import GROQ_PRIMARY, get_secret

    client = Groq(api_key=get_secret("GROQ_API_KEY"), max_retries=1, timeout=120)
    reponse = client.chat.completions.create(
        model=GROQ_PRIMARY,
        messages=[{"role": "system", "content": systeme}, {"role": "user", "content": consigne}],
        max_tokens=4096,
        temperature=0.6,
    )
    return (reponse.choices[0].message.content or "").strip()


def _systeme(langue: str) -> str:
    fin = PARAMETRES["marqueur_fin"]
    return (
        "Tu es un rédacteur professionnel. Tu écris UN chapitre d'un long document, par morceaux successifs.\n"
        f"Langue : {langue}. Écris uniquement le contenu du document, sans phrase d'introduction ni commentaire "
        "sur ton travail, sans répéter le titre du chapitre (il est ajouté automatiquement).\n"
        "Format : markdown. Sous-sections avec ## puis ###. Listes, tableaux (| a | b | puis |---|---|), "
        "**gras**, *italique*. Formules en LaTeX : $x^2$ dans une phrase, $$...$$ seule sur sa ligne ; jamais de "
        "code LaTeX hors de $. Encadrés colorés possibles : une ligne :::info (ou :::astuce, :::attention, "
        ":::definition, :::exemple), le contenu, puis une ligne :::. Pas de HTML.\n"
        "Fond : développe vraiment (explications, exemples chiffrés, cas concrets), sans remplissage ni répétition "
        "des chapitres déjà écrits. N'écris pas de conclusion générale du document sauf si on te le demande.\n"
        f"Quand le chapitre est complet, termine ta réponse par la ligne {fin}. Tant qu'il manque du contenu pour "
        "atteindre la longueur demandée, n'écris pas cette ligne."
    )


def _mots(texte: str) -> int:
    return len(texte.split())


def _consigne_chapitre(etat: dict, indice: int) -> str:
    chapitres = etat["chapitres"]
    chapitre = chapitres[indice]
    cible = chapitre["mots_cible"]
    restants = max(cible - _mots(chapitre["texte"]), 0)
    plan = "\n".join(
        f"{n + 1}. {c['titre']} (~{c['pages']} p.)" + (" <- CHAPITRE EN COURS" if n == indice else "")
        for n, c in enumerate(chapitres)
    )
    morceaux = [f"DOCUMENT : {etat['titre']}"]
    if etat.get("brief"):
        morceaux.append(f"CONSIGNES GÉNÉRALES : {etat['brief']}")
    morceaux.append(f"PLAN :\n{plan}")
    morceaux.append(f"CHAPITRE À ÉCRIRE : {chapitre['titre']}")
    if chapitre.get("consigne"):
        morceaux.append(f"CONSIGNE DU CHAPITRE : {chapitre['consigne']}")
    if indice > 0 and chapitres[indice - 1]["texte"]:
        fin_precedent = chapitres[indice - 1]["texte"][-PARAMETRES["contexte_precedent_caracteres"]:]
        morceaux.append(f"FIN DU CHAPITRE PRÉCÉDENT (pour le fil, ne le répète pas) :\n{fin_precedent}")
    if chapitre["texte"]:
        morceaux.append(
            f"DÉBUT DÉJÀ ÉCRIT DE CE CHAPITRE (fin) :\n{chapitre['texte'][-PARAMETRES['contexte_courant_caracteres']:]}\n"
            "Écris la SUITE, sans reprendre ce qui précède. Si le chapitre était presque terminé, ajoute de nouvelles "
            "sous-sections utiles (approfondissements, exemples, exercices) plutôt que de conclure."
        )
    else:
        morceaux.append("Commence le chapitre.")
    longueur = min(restants, PARAMETRES["mots_max_par_reponse"])
    morceaux.append(
        f"LONGUEUR : le chapitre doit faire environ {cible} mots au total ; il en reste environ {restants} à écrire. "
        f"Dans cette réponse, écris environ {longueur} mots."
    )
    return "\n\n".join(morceaux)


def _nettoyer(texte: str, titre_chapitre: str) -> tuple:
    """Retire le marqueur de fin et un éventuel titre de chapitre répété. Renvoie (texte, fini)."""
    marqueur = PARAMETRES["marqueur_fin"]
    fini = marqueur in texte
    texte = texte.replace(marqueur, "").strip()
    texte = re.sub(r"^```(?:markdown|md)?\s*\n|\n```\s*$", "", texte).strip()
    premiere = texte.split("\n", 1)[0].strip()
    if re.match(r"^#{1,2}\s+", premiere) and re.sub(r"^#+\s+", "", premiere).strip().lower() == titre_chapitre.strip().lower():
        texte = texte.split("\n", 1)[1].strip() if "\n" in texte else ""
    return texte, fini


def _avancer_chapitre(etat: dict, indice: int) -> None:
    """Un appel au modèle d'écriture pour le chapitre `indice`, et mise à jour de son texte."""
    chapitre = etat["chapitres"][indice]
    brut = ecrire_texte(_systeme(etat["langue"]), _consigne_chapitre(etat, indice))
    morceau, fini = _nettoyer(brut, chapitre["titre"])
    chapitre["reponses"] += 1
    if morceau:
        chapitre["texte"] = (chapitre["texte"] + "\n\n" + morceau).strip()
    mots = _mots(chapitre["texte"])
    cible = chapitre["mots_cible"]
    atteint = mots >= cible * PARAMETRES["part_cible_atteinte"]
    assez = fini and mots >= cible * PARAMETRES["part_cible_minimale_si_fin"]
    if atteint or assez or chapitre["reponses"] >= PARAMETRES["reponses_max_par_chapitre"] or not morceau:
        chapitre["fini"] = True


# --- État ------------------------------------------------------------------------------------------------

def _chemin(identifiant: str) -> str:
    return f"{PARAMETRES['dossier']}/{identifiant}.json"


def _sauver(etat: dict) -> None:
    donnees = json.dumps(etat, ensure_ascii=False).encode("utf-8")
    stockage_r2.from_(BUCKET).upload(_chemin(etat["id"]), donnees, {"content-type": "application/json"})


def charger_etat(identifiant: str, user_id: str) -> dict:
    """Relit l'état d'un document long. ValueError (message pour l'IA) si l'identifiant n'est pas le bon."""
    identifiant = (identifiant or "").strip().lower()
    if not _RE_ID.fullmatch(identifiant):
        raise ValueError("reprise_id doit être l'identifiant renvoyé par l'appel précédent de generer_document_long.")
    try:
        etat = json.loads(stockage_r2.from_(BUCKET).download(_chemin(identifiant)))
    except Exception:
        raise ValueError("Ce document long est introuvable : recommence avec un nouveau plan.")
    if etat.get("user_id") and etat["user_id"] != (user_id or ""):
        raise ValueError("Ce document long est introuvable : recommence avec un nouveau plan.")
    return etat


def creer_etat(titre: str, format_: str, plan: list, brief: str, options: dict, langue: str, user_id: str, pages_cible: int = 0) -> dict:
    """Valide le plan et crée l'état. ValueError (message pour l'IA) si le plan est inutilisable."""
    format_ = {"docx": "word", "md": "markdown", "txt": "markdown"}.get(str(format_).strip().lower(), str(format_).strip().lower())
    if format_ not in PARAMETRES["formats"]:
        raise ValueError(f"format doit être l'un de : {', '.join(PARAMETRES['formats'])}.")
    if not str(titre or "").strip():
        raise ValueError("titre est obligatoire.")
    if not isinstance(plan, list) or not plan:
        raise ValueError("plan est obligatoire : une liste de chapitres {\"titre\", \"pages\", \"consigne\"}.")
    if len(plan) > PARAMETRES["chapitres_max"]:
        raise ValueError(f"Au plus {PARAMETRES['chapitres_max']} chapitres.")
    mots_page = PARAMETRES["mots_par_page"][format_]
    chapitres = []
    for numero, element in enumerate(plan, 1):
        if not isinstance(element, dict) or not str(element.get("titre", "")).strip():
            raise ValueError(f"Chapitre {numero} : un titre est obligatoire.")
        try:
            pages = int(element.get("pages") or 0)
        except (TypeError, ValueError):
            pages = 0
        if not 1 <= pages <= PARAMETRES["pages_chapitre_max"]:
            raise ValueError(f"Chapitre {numero} : pages doit être entre 1 et {PARAMETRES['pages_chapitre_max']}.")
        chapitres.append({
            "titre": str(element["titre"]).strip(), "consigne": str(element.get("consigne", "")).strip(),
            "pages": pages, "mots_cible": pages * mots_page, "texte": "", "reponses": 0, "fini": False,
        })
    total = sum(c["pages"] for c in chapitres)
    if total > PARAMETRES["pages_total_max"]:
        raise ValueError(f"Au plus {PARAMETRES['pages_total_max']} pages au total (le plan en demande {total}).")
    return {
        "id": str(uuid.uuid4()), "user_id": user_id or "", "titre": str(titre).strip(), "format": format_,
        "brief": str(brief or "").strip(), "options": options, "langue": langue or "fr", "chapitres": chapitres,
        "pages_cible": int(pages_cible or 0) or total, "phase": "redaction", "extensions": 0, "url": "", "pages": None,
        "avertissements": [],
    }


# --- Assemblage ------------------------------------------------------------------------------------------

def assembler_markdown(etat: dict) -> str:
    separateur = "\n\n\\newpage\n\n" if PARAMETRES["saut_de_page_entre_chapitres"] and etat["format"] != "markdown" else "\n\n"
    parties = [f"# {c['titre']}\n\n{c['texte']}".strip() for c in etat["chapitres"]]
    return separateur.join(parties)


def _mots_total(etat: dict) -> int:
    return sum(_mots(c["texte"]) for c in etat["chapitres"])


def _livrer(etat: dict) -> None:
    """Fabrique le fichier, compte ses pages réelles et range url et pages dans l'état."""
    from core.generation_documents import generer_docx
    from core.generation_pdf_riche import generer_pdf_riche

    markdown = assembler_markdown(etat)
    if len(markdown) > PARAMETRES["source_max_caracteres"]:
        raise ValueError("Le document est trop long pour être assemblé.")
    format_, options = etat["format"], dict(etat["options"])
    if format_ == "word":
        resultat = generer_docx(etat["titre"], markdown, options=options, avec_apercu=True, compter_pages=True)
    elif format_ == "pdf":
        resultat = generer_pdf_riche(etat["titre"], markdown, options)
    else:
        chemin = f"documents/{uuid.uuid4()}.md"
        stockage_r2.from_(BUCKET).upload(chemin, markdown.encode("utf-8"), {"content-type": "text/markdown; charset=utf-8"})
        resultat = {"url": stockage_r2.from_(BUCKET).get_public_url(chemin), "pages": None, "avertissements": []}
    etat["url"] = resultat["url"]
    etat["url_apercu"] = resultat.get("url_apercu")
    etat["avertissements"] = list(resultat.get("avertissements") or [])
    etat["pages"] = resultat.get("pages")


def _pages_estimees(etat: dict) -> int:
    return max(1, math.ceil(_mots_total(etat) / PARAMETRES["mots_par_page"][etat["format"]]))


def _completer_si_court(etat: dict) -> bool:
    """Si le fichier a moins de pages que voulu, rouvre les chapitres avec des pages en plus. True si rouvert."""
    cible = etat["pages_cible"]
    pages = etat["pages"] or _pages_estimees(etat)
    if pages >= cible * PARAMETRES["part_pages_acceptee"] or etat["extensions"] >= PARAMETRES["extensions_max"]:
        return False
    mots = _mots_total(etat)
    mots_par_page_reel = mots / pages if pages else PARAMETRES["mots_par_page"][etat["format"]]
    manque_mots = int((cible - pages) * mots_par_page_reel * 1.05)
    par_chapitre = math.ceil(manque_mots / len(etat["chapitres"]))
    for chapitre in etat["chapitres"]:
        chapitre["mots_cible"] = _mots(chapitre["texte"]) + par_chapitre
        chapitre["pages"] = math.ceil(chapitre["mots_cible"] / mots_par_page_reel)
        chapitre["reponses"] = 0
        chapitre["fini"] = False
    etat["extensions"] += 1
    etat["phase"] = "redaction"
    return True


def avancer(etat: dict, duree_secondes: float = None) -> dict:
    """Travaille jusqu'à la fin du temps imparti ou de la livraison. L'état est sauvegardé après chaque étape."""
    limite = time.monotonic() + (PARAMETRES["duree_appel_secondes"] if duree_secondes is None else duree_secondes)
    etapes = 0
    _sauver(etat)
    while etat["phase"] != "termine":
        if etat["phase"] == "redaction":
            suivant = next((i for i, c in enumerate(etat["chapitres"]) if not c["fini"]), None)
            if suivant is None:
                etat["phase"] = "assemblage"
                _sauver(etat)
                continue
            if etapes and time.monotonic() >= limite:
                break
            _avancer_chapitre(etat, suivant)
            etapes += 1
            _sauver(etat)
        elif etat["phase"] == "assemblage":
            if etapes and time.monotonic() >= limite and etat["format"] != "markdown":
                break
            _livrer(etat)
            etapes += 1
            if not _completer_si_court(etat):
                etat["phase"] = "termine"
            _sauver(etat)
    return etat


def resume_avancement(etat: dict) -> str:
    chapitres = etat["chapitres"]
    finis = sum(1 for c in chapitres if c["fini"])
    mots = _mots_total(etat)
    ligne = f"Avancement : {finis} chapitre(s) sur {len(chapitres)} rédigé(s), environ {mots} mots."
    if etat["extensions"]:
        ligne += f" Complément en cours (tour {etat['extensions']}) : le fichier avait moins de pages que voulu."
    return ligne
