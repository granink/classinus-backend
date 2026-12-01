"""Articles publics : publier, modifier, retirer, lister (30/11/2026, demande de Bourama).

Un article est écrit en markdown, avec une image de couverture. Il est publié :
  - à titre individuel (produit_id vide) : adresse /communaute/articles/<slug> ;
  - au nom d'un produit public : adresse /produits/<slug du produit>/articles/<slug>. Seuls le créateur du produit
    et les rédacteurs qu'il a autorisés par e-mail (table produits_redacteurs) peuvent publier au nom du produit.
L'auteur (auteur_id) reste la personne qui a écrit l'article. Le slug est fixé à la publication et ne change plus
(les liens partagés et l'adresse connue de Google restent valables). Toutes les erreurs sont des HTTPException créées
par erreur_api (code stable, message français et anglais dans core/erreurs.py).
"""
import logging
import re
import unicodedata
import uuid
from datetime import datetime, timezone

from api.auth import supabase
from core import config_articles_publics as cfg
from core import images_articles_publics as images
from core import produits_publics
from core.erreurs import erreur_api


def _maintenant() -> str:
    return datetime.now(timezone.utc).isoformat()


def _est_uuid(valeur: str) -> bool:
    try:
        uuid.UUID(str(valeur))
        return True
    except (ValueError, AttributeError, TypeError):
        return False


def slug_du_titre(titre: str) -> str:
    base = unicodedata.normalize("NFKD", titre or "").encode("ascii", "ignore").decode("ascii").lower()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")[: cfg.SLUG_MAX].strip("-")
    return base or "article"


def _slug_libre(titre: str, produit_id: str | None) -> str:
    """Premier slug non pris dans la même portée (individuels, ou un produit) : titre, titre-2, titre-3..."""
    base = slug_du_titre(titre)
    candidats = [base] if base not in cfg.SLUGS_RESERVES else []
    candidats += [f"{base[: cfg.SLUG_MAX - 5]}-{n}" for n in range(2, 60)]
    requete = supabase.table("articles_publics").select("slug").like("slug", f"{base[: cfg.SLUG_MAX - 5]}%")
    requete = requete.eq("produit_id", produit_id) if produit_id else requete.is_("produit_id", "null")
    pris = {l.get("slug") for l in (requete.execute().data or [])}
    for c in candidats:
        if c not in pris:
            return c
    return f"{base[: cfg.SLUG_MAX - 10]}-{uuid.uuid4().hex[:8]}"


# ---------------------------------------------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------------------------------------------

def _titre(valeur) -> str:
    titre = re.sub(r"\s+", " ", (valeur or "").strip())
    if len(titre) < cfg.TITRE_MIN or len(titre) > cfg.TITRE_MAX:
        raise erreur_api(400, "ARTICLE_TITRE_INVALIDE")
    return titre


def _contenu(valeur) -> str:
    contenu = (valeur or "").replace("\r\n", "\n").strip()
    if len(contenu) > cfg.CONTENU_MAX:
        raise erreur_api(400, "ARTICLE_CONTENU_TROP_LONG", maximum=cfg.CONTENU_MAX)
    return contenu


def valider(donnees: dict, auteur_id: str) -> dict:
    """Vérifie et nettoie les champs envoyés. Renvoie la ligne prête pour la base (sans produit ni slug)."""
    couverture = donnees.get("couverture_chemin") or None
    if couverture and not images.chemin_a_moi(couverture, auteur_id):
        raise erreur_api(400, "ARTICLE_IMAGE_INVALIDE")
    contenu = _contenu(donnees.get("contenu"))
    if len(images.chemins_dans_texte(contenu, auteur_id)) > cfg.IMAGES_PAR_ARTICLE_MAX:
        raise erreur_api(400, "ARTICLE_TROP_D_IMAGES", maximum=cfg.IMAGES_PAR_ARTICLE_MAX)
    return {"titre": _titre(donnees.get("titre")), "contenu": contenu, "couverture_chemin": couverture}


# ---------------------------------------------------------------------------------------------------------------
# Rédacteurs d'un produit (autorisation par e-mail)
# ---------------------------------------------------------------------------------------------------------------

_MOTIF_EMAIL = re.compile(r"^[^@\s,;<>()]+@[^@\s,;<>()]+\.[^@\s,;<>()]+$")


def _email(valeur) -> str:
    email = (valeur or "").strip().lower()
    if not _MOTIF_EMAIL.match(email) or len(email) < 5 or len(email) > 254:
        raise erreur_api(400, "REDACTEUR_EMAIL_INVALIDE")
    return email


def _produit_a_moi(produit_cle: str, auteur_id: str) -> dict:
    ligne = produits_publics._ligne_publiee(produit_cle)
    if not ligne or ligne["auteur_id"] != auteur_id:
        raise erreur_api(404, "PRODUIT_INTROUVABLE")
    return ligne


def lister_redacteurs(produit_cle: str, auteur_id: str) -> list[dict]:
    ligne = _produit_a_moi(produit_cle, auteur_id)
    try:
        res = (
            supabase.table("produits_redacteurs").select("email,created_at")
            .eq("produit_id", ligne["id"]).order("created_at").execute()
        )
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (rédacteurs du produit {ligne['id']}) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_CHARGER_ARTICLES")
    return [{"email": r["email"], "ajoute_le": r.get("created_at")} for r in (res.data or [])]


def ajouter_redacteur(produit_cle: str, auteur_id: str, email_brut: str, email_createur: str | None) -> list[dict]:
    ligne = _produit_a_moi(produit_cle, auteur_id)
    email = _email(email_brut)
    if email == (email_createur or "").strip().lower():
        raise erreur_api(400, "REDACTEUR_EST_CREATEUR")
    try:
        existants = supabase.table("produits_redacteurs").select("email").eq("produit_id", ligne["id"]).execute().data or []
        if any(r["email"] == email for r in existants):
            return lister_redacteurs(produit_cle, auteur_id)
        if len(existants) >= cfg.REDACTEURS_PAR_PRODUIT_MAX:
            raise erreur_api(409, "REDACTEURS_LIMITE_ATTEINTE", maximum=cfg.REDACTEURS_PAR_PRODUIT_MAX)
        supabase.table("produits_redacteurs").insert({
            "produit_id": ligne["id"], "email": email, "ajoute_par": auteur_id,
        }).execute()
    except Exception as e:
        if hasattr(e, "status_code") and hasattr(e, "detail"):
            raise
        logging.error(f"ERREUR SUPABASE (ajout rédacteur au produit {ligne['id']}) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_MODIFIER_REDACTEURS")
    return lister_redacteurs(produit_cle, auteur_id)


def retirer_redacteur(produit_cle: str, auteur_id: str, email_brut: str) -> list[dict]:
    ligne = _produit_a_moi(produit_cle, auteur_id)
    email = _email(email_brut)
    try:
        supabase.table("produits_redacteurs").delete().eq("produit_id", ligne["id"]).eq("email", email).execute()
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (retrait rédacteur du produit {ligne['id']}) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_MODIFIER_REDACTEURS")
    return lister_redacteurs(produit_cle, auteur_id)


def _est_redacteur(produit_id: str, email: str | None) -> bool:
    adresse = (email or "").strip().lower()
    if not adresse:
        return False
    try:
        res = (
            supabase.table("produits_redacteurs").select("email")
            .eq("produit_id", produit_id).eq("email", adresse).limit(1).execute()
        )
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (rédacteur {produit_id}) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_CHARGER_ARTICLES")
    return bool(res.data)


def peut_ecrire_pour(produit: dict, user_id: str, email: str | None) -> bool:
    """Le créateur du produit, ou un rédacteur qu'il a autorisé par e-mail."""
    return produit["auteur_id"] == user_id or _est_redacteur(produit["id"], email)


def produits_ou_ecrire(user_id: str, email: str | None) -> list[dict]:
    """Produits publiés au nom desquels cette personne peut écrire (les siens et ceux où elle est rédactrice)."""
    try:
        siens = (
            supabase.table("produits_publics").select("id,slug,nom,logo_chemin,auteur_id")
            .eq("auteur_id", user_id).eq("statut", "publie").order("nom").execute().data or []
        )
        adresse = (email or "").strip().lower()
        autres: list[dict] = []
        if adresse:
            liens = supabase.table("produits_redacteurs").select("produit_id").eq("email", adresse).execute().data or []
            ids = [l["produit_id"] for l in liens]
            if ids:
                autres = (
                    supabase.table("produits_publics").select("id,slug,nom,logo_chemin,auteur_id")
                    .in_("id", ids).eq("statut", "publie").order("nom").execute().data or []
                )
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (produits où écrire, compte {user_id}) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_CHARGER_ARTICLES")
    return [
        {"id": p["id"], "slug": p.get("slug"), "nom": p["nom"], "logo_url": images_url(p.get("logo_chemin")), "createur": p["auteur_id"] == user_id}
        for p in siens + autres
    ]


def images_url(chemin: str | None) -> str | None:
    return produits_publics.url_image(chemin)


# ---------------------------------------------------------------------------------------------------------------
# Lecture
# ---------------------------------------------------------------------------------------------------------------

def _produits_par_id(ids: list[str]) -> dict[str, dict]:
    ids = sorted({i for i in ids if i})
    if not ids:
        return {}
    try:
        res = (
            supabase.table("produits_publics").select("id,slug,nom,logo_chemin,statut")
            .in_("id", ids).execute()
        )
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (produits des articles) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_CHARGER_ARTICLES")
    return {p["id"]: p for p in (res.data or [])}


def presenter(ligne: dict, produits: dict[str, dict], noms: dict[str, str], mon_id: str | None, mon_email: str | None = None) -> dict:
    produit = produits.get(ligne.get("produit_id") or "")
    est_a_moi = mon_id is not None and ligne["auteur_id"] == mon_id
    return {
        "id": ligne["id"],
        "slug": ligne["slug"],
        "titre": ligne["titre"],
        "contenu": ligne.get("contenu") or "",
        "couverture_chemin": ligne.get("couverture_chemin"),
        "couverture_url": images.url_image(ligne.get("couverture_chemin")),
        "produit": (
            {"id": produit["id"], "slug": produit.get("slug"), "nom": produit["nom"], "logo_url": images_url(produit.get("logo_chemin"))}
            if produit else None
        ),
        "auteur_nom": noms.get(ligne["auteur_id"]) or None,
        "publie_le": ligne.get("publie_le"),
        "modifie_le": ligne.get("updated_at"),
        "est_a_moi": est_a_moi,
    }


def _visible(ligne: dict, produits: dict[str, dict]) -> bool:
    """Un article d'un produit retiré ou supprimé n'est plus visible."""
    if not ligne.get("produit_id"):
        return True
    produit = produits.get(ligne["produit_id"])
    return bool(produit) and produit.get("statut") == "publie"


def _mots(mot_cle: str) -> list[str]:
    propre = re.sub(r"[,()%*\\\"']", " ", (mot_cle or ""))
    mots, vus = [], set()
    for mot in propre.split():
        bas = mot.lower()
        if len(bas) < 2 or bas in vus:
            continue
        vus.add(bas)
        mots.append(mot[:60])
        if len(mots) >= cfg.RECHERCHE_MOTS_MAX:
            break
    return mots


def lister(
    q: str = "", portee: str = "tous", produit: str = "", decalage: int = 0, limite: int = 0,
    mon_id: str | None = None, mon_email: str | None = None,
) -> list[dict]:
    """portee : "tous" (défaut), "individuels" ou "produits". produit : slug ou identifiant d'un produit, pour ne voir que
    ses articles (utilisé par la page du produit)."""
    limite = max(1, min(limite or cfg.LISTE_LIMITE_DEFAUT, cfg.LISTE_LIMITE_MAX))
    decalage = max(0, decalage)
    portee = portee if portee in cfg.PORTEES else "tous"
    try:
        requete = supabase.table("articles_publics").select("*").eq("statut", "publie")
        if produit.strip():
            ligne_produit = produits_publics._ligne_publiee(produit)
            if not ligne_produit:
                return []
            requete = requete.eq("produit_id", ligne_produit["id"])
        elif portee == "individuels":
            requete = requete.is_("produit_id", "null")
        elif portee == "produits":
            requete = requete.not_.is_("produit_id", "null")
        mots = _mots(q)
        if mots:
            requete = requete.or_(",".join(f"{c}.ilike.%{m}%" for m in mots for c in ("titre", "contenu")))
        res = requete.order("publie_le", desc=True).order("id").range(decalage, decalage + limite - 1).execute()
    except Exception as e:
        if hasattr(e, "status_code") and hasattr(e, "detail"):
            raise
        logging.error(f"ERREUR SUPABASE (liste des articles publics) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_CHARGER_ARTICLES")
    lignes = res.data or []
    produits = _produits_par_id([l.get("produit_id") for l in lignes])
    lignes = [l for l in lignes if _visible(l, produits)]
    noms = produits_publics._noms_createurs([l["auteur_id"] for l in lignes])
    liste = [presenter(l, produits, noms, mon_id, mon_email) for l in lignes]
    # La liste ne renvoie pas le texte entier : seulement de quoi faire un extrait (les pages lisent l'article seul).
    for a in liste:
        a["contenu"] = a["contenu"][:600]
    return liste


def _ligne_article(cle: str, produit_id: str | None) -> dict | None:
    """Article publié retrouvé par son slug (ou son identifiant) dans sa portée : individuels, ou un produit."""
    cle = (cle or "").strip().lower()
    if not cle:
        return None
    colonne = "id" if _est_uuid(cle) else "slug"
    try:
        requete = supabase.table("articles_publics").select("*").eq(colonne, cle).eq("statut", "publie")
        requete = requete.eq("produit_id", produit_id) if produit_id else requete.is_("produit_id", "null")
        res = requete.maybe_single().execute()
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (article public {cle}) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_CHARGER_ARTICLES")
    return res.data if res and res.data else None


def obtenir(cle: str, produit_cle: str | None = None, mon_id: str | None = None, mon_email: str | None = None) -> dict:
    """Détail d'un article publié. Un article retiré, inconnu, ou d'un produit retiré donne toujours 404."""
    produit_id = None
    if produit_cle:
        produit = produits_publics._ligne_publiee(produit_cle)
        if not produit:
            raise erreur_api(404, "ARTICLE_INTROUVABLE")
        produit_id = produit["id"]
    ligne = _ligne_article(cle, produit_id)
    if not ligne:
        raise erreur_api(404, "ARTICLE_INTROUVABLE")
    produits = _produits_par_id([ligne.get("produit_id")])
    if not _visible(ligne, produits):
        raise erreur_api(404, "ARTICLE_INTROUVABLE")
    return presenter(ligne, produits, produits_publics._noms_createurs([ligne["auteur_id"]]), mon_id, mon_email)


def mes_articles(auteur_id: str, email: str | None) -> list[dict]:
    """Tous mes articles publiés, individuels et au nom d'un produit (la page Perso les range en dossiers par produit)."""
    try:
        res = (
            supabase.table("articles_publics").select("*")
            .eq("auteur_id", auteur_id).eq("statut", "publie").order("publie_le", desc=True).execute()
        )
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (mes articles publics) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_CHARGER_ARTICLES")
    lignes = res.data or []
    produits = _produits_par_id([l.get("produit_id") for l in lignes])
    lignes = [l for l in lignes if _visible(l, produits)]
    liste = [presenter(l, produits, {}, auteur_id, email) for l in lignes]
    for a in liste:
        a["contenu"] = a["contenu"][:600]
    return liste


# ---------------------------------------------------------------------------------------------------------------
# Écriture
# ---------------------------------------------------------------------------------------------------------------

def chemins_rattaches(auteur_id: str) -> set[str]:
    """Chemins d'images rattachés à un article de ce compte (couverture et images du texte), retiré ou non."""
    res = supabase.table("articles_publics").select("contenu,couverture_chemin").eq("auteur_id", auteur_id).execute()
    chemins: set[str] = set()
    for ligne in res.data or []:
        chemins |= images.chemins_dans_texte(ligne.get("contenu") or "", auteur_id)
        if ligne.get("couverture_chemin"):
            chemins.add(ligne["couverture_chemin"])
    return chemins


def _chemins_ligne(ligne: dict, auteur_id: str) -> set[str]:
    chemins = images.chemins_dans_texte(ligne.get("contenu") or "", auteur_id)
    if ligne.get("couverture_chemin"):
        chemins.add(ligne["couverture_chemin"])
    return chemins


def envoyer_image(auteur_id: str, octets: bytes, type_mime: str) -> dict:
    return images.envoyer_image(auteur_id, octets, type_mime, lambda: chemins_rattaches(auteur_id))


def _nombre_de_mes_articles(auteur_id: str) -> int:
    res = supabase.table("articles_publics").select("id").eq("auteur_id", auteur_id).eq("statut", "publie").execute()
    return len(res.data or [])


def publier(donnees: dict, auteur_id: str, email: str | None) -> dict:
    """donnees["produit_id"] vide : article individuel. Rempli : publié au nom de ce produit (créateur ou rédacteur)."""
    ligne = valider(donnees, auteur_id)
    produit_cle = (donnees.get("produit_id") or "").strip() or None
    produit = None
    if produit_cle:
        produit = produits_publics._ligne_publiee(produit_cle)
        if not produit:
            raise erreur_api(404, "PRODUIT_INTROUVABLE")
        if not peut_ecrire_pour(produit, auteur_id, email):
            raise erreur_api(403, "ARTICLE_PRODUIT_NON_AUTORISE")
    produit_id = produit["id"] if produit else None
    try:
        if _nombre_de_mes_articles(auteur_id) >= cfg.ARTICLES_PAR_COMPTE_MAX:
            raise erreur_api(409, "ARTICLE_LIMITE_ATTEINTE", maximum=cfg.ARTICLES_PAR_COMPTE_MAX)
        maintenant = _maintenant()
        res = None
        for essai in range(3):
            try:
                res = supabase.table("articles_publics").insert({
                    **ligne, "slug": _slug_libre(ligne["titre"], produit_id), "auteur_id": auteur_id,
                    "produit_id": produit_id, "statut": "publie", "publie_le": maintenant, "updated_at": maintenant,
                }).execute()
                break
            except Exception as e:
                # Deux articles du même titre au même instant : le slug a été pris entre-temps, on en cherche un autre.
                if essai == 2 or "slug" not in str(e).lower():
                    raise
    except Exception as e:
        if hasattr(e, "status_code") and hasattr(e, "detail"):
            raise
        logging.error(f"ERREUR SUPABASE (publication article) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_PUBLIER_ARTICLE")
    produits = {produit["id"]: produit} if produit else {}
    return presenter(res.data[0], produits, {}, auteur_id, email)


def _ma_ligne(article_id: str, auteur_id: str) -> dict:
    if not _est_uuid(article_id):
        raise erreur_api(404, "ARTICLE_INTROUVABLE")
    try:
        res = supabase.table("articles_publics").select("*").eq("id", article_id).eq("statut", "publie").maybe_single().execute()
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (article {article_id}) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_CHARGER_ARTICLES")
    ligne = res.data if res and res.data else None
    if not ligne or ligne["auteur_id"] != auteur_id:
        raise erreur_api(404, "ARTICLE_INTROUVABLE")
    return ligne


def modifier(article_id: str, donnees: dict, auteur_id: str, email: str | None) -> dict:
    """Seul l'auteur modifie son article. Le produit et l'adresse ne changent plus. Un article publié au nom d'un produit
    ne se modifie que tant que l'auteur y est encore autorisé."""
    ancienne = _ma_ligne(article_id, auteur_id)
    produit = None
    if ancienne.get("produit_id"):
        res = supabase.table("produits_publics").select("*").eq("id", ancienne["produit_id"]).maybe_single().execute()
        produit = res.data if res and res.data else None
        if not produit or not peut_ecrire_pour(produit, auteur_id, email):
            raise erreur_api(403, "ARTICLE_PRODUIT_NON_AUTORISE")
    ligne = valider(donnees, auteur_id)
    try:
        res = supabase.table("articles_publics").update({**ligne, "updated_at": _maintenant()}).eq("id", article_id).execute()
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (modification article {article_id}) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_MODIFIER_ARTICLE")
    nouvelle = res.data[0]
    images.supprimer_fichiers(_chemins_ligne(ancienne, auteur_id) - _chemins_ligne(nouvelle, auteur_id))
    produits = {produit["id"]: produit} if produit else {}
    return presenter(nouvelle, produits, {}, auteur_id, email)


def supprimer(article_id: str, auteur_id: str) -> None:
    ligne = _ma_ligne(article_id, auteur_id)
    try:
        supabase.table("articles_publics").delete().eq("id", article_id).execute()
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (suppression article {article_id}) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_RETIRER_ARTICLE")
    images.supprimer_fichiers(_chemins_ligne(ligne, auteur_id))


def retirer_par_admin(article_id: str, motif: str) -> None:
    """Retrait par un administrateur : l'article disparaît du public mais la ligne reste, avec le motif."""
    try:
        supabase.table("articles_publics").update({
            "statut": "retire", "retire_motif": (motif or "").strip()[:500] or None, "retire_le": _maintenant(),
        }).eq("id", article_id).execute()
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (retrait admin article {article_id}) : {e}")
        raise erreur_api(500, "IMPOSSIBLE_DE_RETIRER_ARTICLE")
