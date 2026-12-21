"""Construction d'une présentation PowerPoint (.pptx) à partir d'une liste de diapositives.

Chaque diapositive est un dictionnaire. Clés reconnues (toutes facultatives sauf une au moins) :
    titre     : titre de la diapositive
    contenu   : texte en markdown simple (puces, sous-puces, **gras**, *italique*, `code`, blocs de
                code, liens, tableaux, ![image](url)) et formules LaTeX ($...$ dans une phrase,
                $$...$$ seule)
    puces     : liste de textes, chacun devient une puce (même mise en forme que contenu)
    notes     : notes de l'orateur (non visibles sur la diapositive)
    tableau   : {"en_tetes": [...], "lignes": [[...], ...]}
    graphique : {"type": "colonnes|barres|ligne|camembert", "categories": [...],
                 "series": [{"nom": "...", "valeurs": [...]}]}
    image     : "https://..." ou {"url": "https://...", "legende": "...", + réglages facultatifs}
    images    : liste d'images de la même forme
Réglages facultatifs d'une image (décidés par l'IA selon la demande ; sans eux, l'image se place comme avant) :
    position      : "gauche", "droite", "haut", "bas", "centre" ou "plein" (plein cadre)
    taille        : pourcentage de la zone de la diapositive (10 à 100), 100 avec "plein"
    cadrage       : "remplir" (l'image remplit sa zone, rognée) ou "entiere" (entière, avec des marges)
    texte_dessus  : phrase posée sur l'image, sur un voile pour rester lisible
    schema    : {"type": "processus|cycle", "etapes": [texte ou {"titre": "...", "texte": "..."}, ...]}
                (étapes reliées par de vraies flèches, formes modifiables dans PowerPoint)
    transition: "fondu", "poussee", "balayage" ou "aucune" (remplace celle de toute la présentation)
    animation : "puces" (les puces apparaissent une par une au clic), "etapes" (les étapes d'un schéma apparaissent
                une par une au clic avec leur flèche, sur toutes les parties du schéma) ou "aucune"
Une diapositive qui n'a qu'un titre devient une page de section.

Règle (12/12/2026) : rien ne doit être perdu. Ce qui ne tient pas sur une diapositive continue sur
la suivante, dont le titre porte la mention (2/3) ; ce qui ne peut pas être ajouté est signalé.

Les réglages visuels sont dans PARAMETRES : aucune valeur n'est écrite dans le code plus bas.
"""
import base64
import io
import json
import logging
import math
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE, PP_PLACEHOLDER
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from lxml import etree
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from core.couleurs_documents import couleur_de_secours, couleur_valide, lisible, melange, teinte_tournee
from core import langages_pptx, theme_pptx
from core.formules_pptx import image_de_formule, lignes_de_formule, segments_en_ligne
from core.theme_pptx import MODE_ANCIEN, MODE_CLASSINUS, MODE_MODELE

PARAMETRES = {
    "largeur_po": 13.333,
    "hauteur_po": 7.5,
    "marge_po": 0.7,
    "haut_titre_po": 0.35,
    "hauteur_titre_po": 0.95,
    "tailles_titre_pt": [32, 28, 26, 24, 22],
    "taille_titre_couverture_pt": [48, 40, 34, 28],
    "taille_sous_titre_pt": 22,
    "taille_numero_pt": 12,
    "tailles_corps_pt": [32, 30, 28, 26, 24, 22, 20, 18, 16],
    "taille_pagination_pt": 20,
    "taille_min_une_colonne_pt": 22,
    "taille_min_deux_colonnes_pt": 16,
    "taille_code_pt": 16,
    "police_code": "Consolas",
    "interligne": 1.2,
    "facteur_largeur_caractere": 0.45,
    "espace_apres_pt": 10,
    "retrait_puce_po": 0.32,
    "hauteur_barre_po": 0.08,
    "largeur_barre_po": 1.2,
    "tailles_tableau_pt": [28, 26, 24, 22, 20, 18, 16, 14, 12],
    "tableau_remplissage": 0.9,
    "tableau_etirement_max": 3.0,
    "remplissage_vertical": 0.8,
    "espace_apres_max_facteur": 2.5,
    "ecart_colonnes_po": 0.5,
    "colonnes_max": 3,
    "hauteur_entete_colonne_po": 0.6,
    "taille_entete_colonne_pt": 22,
    "chiffres_max": 8,
    "chiffres_par_ligne_max": 4,
    "tailles_chiffre_pt": [54, 44, 36, 28],
    "tailles_libelle_pt": [20, 18, 16, 14],
    "tailles_citation_pt": [36, 32, 28, 24, 20],
    "taille_auteur_citation_pt": 20,
    "colonnes_max_par_tableau": 8,
    "taille_graphique_pt": 14,
    "part_texte_avec_visuel": 0.46,
    "ecart_po": 0.3,
    "taille_image_defaut_pct": {"gauche": 54, "droite": 54, "haut": 50, "bas": 50, "centre": 80, "plein": 100},
    "taille_image_min_pct": 10,
    "part_min_texte": 0.25,
    "voile_opacite": 0.6,
    "voile_hauteur_max": 0.85,
    "voile_marge_po": 0.3,
    "tailles_texte_dessus_pt": [28, 24, 20, 18, 16],
    "diapositives_max": 300,
    "entrees_par_sommaire": 9,
    "image_octets_max": 12 * 1024 * 1024,
    "image_pixels_max": 2000,
    "image_delai_s": 15,
    "presentation_octets_max": 40 * 1024 * 1024,
    # Couverture et sections (zone du titre et du sous-titre), reprises par les mises en page du thème
    "couverture_decalage_po": 0.3,
    "couverture_part_largeur": 0.68,
    "couverture_haut_po": 1.7,
    "couverture_hauteur_po": 2.6,
    "sous_titre_haut_po": 4.55,
    "sous_titre_hauteur_po": 1.6,
    # Thème, masque et mises en page écrits dans le fichier (core/theme_pptx.py)
    "espace_corps_po": 0.3,
    "bas_reserve_po": 0.7,
    "taille_titre_gabarit_pt": 32,
    "tailles_corps_gabarit_pt": [28, 24, 20, 18, 16],
    "taille_pied_gabarit_pt": 12,
    "pied_haut_depuis_bas_po": 0.6,
    "pied_hauteur_po": 0.4,
    "pied_cote_po": 2.8,
    "pied_centre_po": 5.0,
    "numero_largeur_po": 1.5,
    # Modèle fourni par la personne
    "police_modele_secours": "Calibri",
    "modele_largeur_titre_min": 0.6,
    "modele_bas_reserve_min_po": 0.3,
    "modele_bas_reserve_max_po": 1.5,
    "schema_etapes_max": 8,
    "schema_cycle_min": 3,
    "schema_par_ligne_max": 4,
    "schema_ecart_fleche_po": 0.6,
    "schema_ecart_ligne_po": 0.7,
    "schema_hauteur_max_po": 1.8,
    "schema_titre_court_car": 40,
    "schema_cycle_largeur_po": 2.9,
    "schema_cycle_hauteur_po": 1.3,
    "schema_tailles_pt": [20, 18, 16, 14, 12],
    "schema_epaisseur_fleche_pt": 2.5,
    "schema_marge_texte_po": 0.15,
    "animation_duree_ms": 500,
}

# Aucune palette n'est imposée (12/12/2026) : l'IA choisit les couleurs selon le contenu.
DECORS = ("bande", "cercles", "filet", "angle", "pastilles", "double")
POLICES_TITRE = ("Calibri", "Georgia", "Trebuchet MS", "Times New Roman", "Arial", "Segoe UI", "Cambria",
                 "Verdana", "Garamond", "Century Gothic", "Palatino Linotype", "Tahoma")
POLICES_CORPS = ("Calibri", "Arial", "Segoe UI", "Verdana", "Tahoma", "Georgia", "Cambria")
POLICE_CORPS = POLICES_CORPS[0]
# Si l'IA n'en donne aucune : une teinte tirée du titre, pour ne pas sortir toujours le même document.
SECOURS = {"fond": "FFFFFF", "texte": "1A1A1A"}

POSITIONS_IMAGE = {
    "gauche": "gauche", "droite": "droite", "haut": "haut", "bas": "bas", "centre": "centre",
    "plein": "plein", "plein cadre": "plein", "plein ecran": "plein",
}
CADRAGES_IMAGE = {
    "remplir": "remplir", "rogner": "remplir", "recadrer": "remplir",
    "entiere": "entiere", "entier": "entiere", "marges": "entiere",
}

# Transitions entre diapositives : nom accepté (sans accent) -> balise PowerPoint et réglages.
TRANSITIONS = {
    "fondu": ("fade", {}),
    "poussee": ("push", {"dir": "l"}),
    "balayage": ("wipe", {"dir": "l"}),
}
AUCUNE = ("aucune", "aucun", "non", "none", "sans")
TYPES_SCHEMA = ("processus", "cycle")

_NOM_PUCES = "classinus_puces"
_NOM_NUMERO = "classinus_numero"
_NOM_HORS_NUMERO = "classinus_hors_numero"

_RE_PUCE = re.compile(r"^(\s*)(?:[-*•+]|(\d+)[.)])\s+(.*\S)\s*$")
_RE_IMAGE = re.compile(r"!\[([^\]]*)\]\(\s*(https?://[^)\s]+)[^)]*\)")
_RE_TITRE = re.compile(r"^\s*#{1,6}\s+(.*\S)\s*$")
_RE_LIGNE_TABLEAU = re.compile(r"^\s*\|.*\|\s*$")
_RE_SEPARATEUR_TABLEAU = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
# Blocs isolés du texte : code, $$...$$, \[...\], environnements LaTeX.
_RE_BLOC = re.compile(
    r"(?s)```[^\n]*\n(?P<code>.*?)(?:```|\Z)"
    r"|\$\$(?P<d>.+?)\$\$"
    r"|\\\[(?P<c>.+?)\\\]"
    r"|(?P<e>\\begin\{(?P<env>equation|align|gather)\*?\}.+?\\end\{(?P=env)\*?\})"
)
# Une formule dans une phrase qui a des fractions, sommes, racines... est dessinée (image) au lieu d'être aplatie.
_RE_FORMULE_COMPLEXE = re.compile(r"\\(?:d|t)?frac|\\sum|\\prod|\\int|\\iint|\\oint|\\sqrt|\\lim|\\binom|\\begin")
_RE_EN_LIGNE = re.compile(
    r"`(?P<c>[^`]+)`"
    r"|\\\((?P<f2>.+?)\\\)"
    r"|(?<![\\$])\$(?![\s$])(?P<f>(?:\\.|[^$\\])+?)(?<!\s)\$(?![\d$])"
    r"|\*\*\*(?P<gi>.+?)\*\*\*"
    r"|\*\*(?P<g>.+?)\*\*"
    r"|__(?P<g2>.+?)__"
    r"|(?<![\w*])\*(?!\s)(?P<i>[^*]+?)(?<!\s)\*(?![\w*])"
    r"|(?<![\w_])_(?!\s)(?P<i2>[^_]+?)(?<!\s)_(?![\w_])"
    r"|\[(?P<lt>[^\]]+)\]\((?P<lu>https?://[^)\s]+)\)"
)

_TYPES_GRAPHIQUE = {
    "colonnes": XL_CHART_TYPE.COLUMN_CLUSTERED,
    "barres": XL_CHART_TYPE.BAR_CLUSTERED,
    "ligne": XL_CHART_TYPE.LINE_MARKERS,
    "camembert": XL_CHART_TYPE.PIE,
}


def _couleur(hexa: str) -> RGBColor:
    return RGBColor.from_string(hexa.upper())


def _sur(fond: str) -> str:
    """Couleur de texte lisible sur un fond donné."""
    r, v, b = (int(fond[i:i + 2], 16) for i in (0, 2, 4))
    return "111111" if 0.299 * r + 0.587 * v + 0.114 * b > 150 else "FFFFFF"


def _texte_propre(valeur) -> str:
    return "" if valeur is None else str(valeur).strip()


def _palette(couleurs, titre: str, decor: str, police_titre: str, police_corps: str = "", langage: str = "") -> dict:
    """Construit la palette à partir des couleurs choisies par l'IA, en garantissant la lisibilité."""
    couleurs = couleurs if isinstance(couleurs, dict) else {}
    choix = {cle: couleur_valide(couleurs.get(cle)) for cle in ("fond", "texte", "principale", "accent", "couverture")}
    fond = choix["fond"] or SECOURS["fond"]
    principale = choix["principale"]
    if not principale:
        principale = couleur_de_secours(titre)
    accent = choix["accent"] or principale
    couverture = choix["couverture"] or principale
    decor = decor if decor in DECORS else DECORS[0]
    police = next((p for p in POLICES_TITRE if p.lower() == police_titre.lower()), POLICES_TITRE[0])
    police_texte = next((p for p in POLICES_CORPS if p.lower() == police_corps.lower()), POLICE_CORPS)
    texte = lisible(choix["texte"] or SECOURS["texte"], fond)
    return {
        "fond": fond, "texte": texte, "principale": lisible(principale, fond), "accent": accent,
        "discret": lisible(melange(texte, fond, 0.4), fond), "zebre": melange(fond, accent, 0.09),
        "couverture_fond": couverture, "couverture_texte": _sur(couverture),
        "police_titre": police, "police": police_texte, "decor": decor,
        "langage": langages_pptx.nom_valide(langage) or langages_pptx.CLASSIQUE,
        "series": [principale, accent if accent != principale else teinte_tournee(principale, 0.5),
                   teinte_tournee(principale, 0.17), teinte_tournee(principale, -0.17),
                   melange(principale, texte, 0.5), melange(principale, fond, 0.5)],
    }


# --- Lecture du contenu ----------------------------------------------------

def _morceau(texte: str, **style) -> dict:
    return {"t": texte, "g": False, "i": False, "code": False, "niveau": 0, "lien": "", "latex": "", **style}


def _morceaux(texte: str, gras: bool = False) -> list:
    """Découpe une ligne en morceaux stylés (markdown en ligne et formules)."""
    resultat, position = [], 0

    def ajouter(t, **style):
        if t:
            resultat.append(_morceau(t, **{"g": gras, **style}))

    for trouve in _RE_EN_LIGNE.finditer(texte):
        ajouter(texte[position:trouve.start()])
        g = trouve.groupdict()
        formule = g["f"] or g["f2"]
        if formule and _RE_FORMULE_COMPLEXE.search(formule):
            # Texte de secours si la formule ne peut pas être dessinée ; voir _preparer_formules.
            ajouter("".join(t for t, _ in segments_en_ligne(formule)), latex=formule.strip())
        elif formule:
            for t, niveau in segments_en_ligne(formule):
                ajouter(t, niveau=niveau)
        elif g["c"]:
            ajouter(g["c"], code=True)
        elif g["gi"]:
            ajouter(g["gi"], g=True, i=True)
        elif g["g"] or g["g2"]:
            resultat.extend(_morceaux(g["g"] or g["g2"], gras=True))
        elif g["i"] or g["i2"]:
            resultat.extend({**m, "i": True} for m in _morceaux(g["i"] or g["i2"], gras=gras))
        else:
            ajouter(g["lt"], lien=g["lu"])
        position = trouve.end()
    ajouter(texte[position:])
    return resultat


def _brut(morceaux: list) -> str:
    return "".join(m["t"] for m in morceaux)


def _paragraphe(morceaux: list, puce=None, retrait: int = 0, code: bool = False) -> dict:
    return {"genre": "paragraphe", "morceaux": morceaux, "puce": puce, "retrait": retrait, "code": code}


def _decouper_cellules(ligne: str) -> list:
    contenu = ligne.strip()
    contenu = contenu[1:] if contenu.startswith("|") else contenu
    contenu = contenu[:-1] if contenu.endswith("|") else contenu
    return [c.replace("\\|", "|").strip() for c in re.split(r"(?<!\\)\|", contenu)]


def _sans_accent(texte: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texte) if unicodedata.category(c) != "Mn")


def _mot_cle(valeur) -> str:
    return _sans_accent(_texte_propre(valeur)).lower().replace("_", " ").replace("-", " ")


def _reglages_image(donnees: dict) -> tuple:
    """Réglages facultatifs d'une image. Renvoie (réglages reconnus, phrases pour ce qui est ignoré)."""
    reglages, ignores = {}, []
    if _texte_propre(donnees.get("position")):
        position = POSITIONS_IMAGE.get(_mot_cle(donnees.get("position")))
        if position:
            reglages["position"] = position
        else:
            ignores.append(f"la position d'image « {_texte_propre(donnees.get('position'))[:30]} » est inconnue "
                           "(gauche, droite, haut, bas, centre ou plein) : l'image garde sa place habituelle.")
    if _texte_propre(donnees.get("cadrage")):
        cadrage = CADRAGES_IMAGE.get(_mot_cle(donnees.get("cadrage")))
        if cadrage:
            reglages["cadrage"] = cadrage
        else:
            ignores.append(f"le cadrage d'image « {_texte_propre(donnees.get('cadrage'))[:30]} » est inconnu "
                           "(remplir ou entiere) : il a été ignoré.")
    if _texte_propre(donnees.get("taille")):
        try:
            taille = float(_texte_propre(donnees.get("taille")).replace("%", "").replace(",", ".").strip())
        except ValueError:
            taille = 0.0
        if taille > 0:
            reglages["taille"] = min(100.0, max(float(PARAMETRES["taille_image_min_pct"]), taille))
        else:
            ignores.append("la taille d'image doit être un pourcentage de la diapositive (10 à 100) : elle a été ignorée.")
    if _texte_propre(donnees.get("texte_dessus")):
        reglages["texte"] = _texte_propre(donnees.get("texte_dessus"))
    return reglages, ignores


def _reglages_de(visuel: dict) -> dict:
    """Réglages d'une image (vide pour un tableau, un graphique ou une image sans réglage)."""
    return (visuel.get("reglages") or {}) if visuel.get("genre") == "image" else {}


def _position_image(reglages: dict, avec_texte: bool) -> str:
    """Position retenue, ou "" si l'image garde sa place habituelle. Une taille seule suffit à la placer."""
    if reglages.get("position"):
        return reglages["position"]
    if reglages.get("taille"):
        return "droite" if avec_texte else "centre"
    return ""


def _taille_image(reglages: dict, position: str) -> float:
    return reglages.get("taille") or PARAMETRES["taille_image_defaut_pct"][position]


def _lire_texte(texte: str, flux: list, visuels: list) -> None:
    """Lit un texte sans bloc de code ni formule isolée."""
    lignes = texte.split("\n")
    i = 0
    while i < len(lignes):
        ligne = lignes[i]
        if _RE_LIGNE_TABLEAU.match(ligne) and i + 1 < len(lignes) and _RE_SEPARATEUR_TABLEAU.match(lignes[i + 1]):
            en_tetes = _decouper_cellules(ligne)
            i += 2
            corps = []
            while i < len(lignes) and _RE_LIGNE_TABLEAU.match(lignes[i]):
                corps.append(_decouper_cellules(lignes[i]))
                i += 1
            visuels.append({"genre": "tableau", "donnees": {"en_tetes": en_tetes, "lignes": corps}})
            continue
        i += 1
        for legende, url in _RE_IMAGE.findall(ligne):
            visuels.append({"genre": "image", "url": url, "legende": legende.strip()})
        ligne = _RE_IMAGE.sub("", ligne)
        if ligne.strip() in ("", "-", "*", "+", "•"):
            continue
        puce = _RE_PUCE.match(ligne)
        titre = _RE_TITRE.match(ligne)
        if puce:
            retrait = 1 if len(puce.group(1).expandtabs(4)) >= 2 else 0
            flux.append(_paragraphe(_morceaux(puce.group(3)), "numero" if puce.group(2) else "puce", retrait))
        elif titre:
            flux.append(_paragraphe(_morceaux(titre.group(1), gras=True)))
        else:
            # Une phrase d'introduction (finissant par deux points) ne prend pas de puce.
            flux.append(_paragraphe(_morceaux(ligne.strip()), None if ligne.rstrip().endswith(":") else "puce"))


def _lire_contenu(diapositive: dict) -> tuple:
    """Renvoie (flux de texte dans l'ordre de lecture, visuels)."""
    flux, visuels = [], []
    sources = [_texte_propre(diapositive.get("contenu"))]
    puces = diapositive.get("puces")
    if isinstance(puces, (list, tuple)):
        sources.append("\n".join(
            p if _RE_PUCE.match(p) or _RE_BLOC.fullmatch(p) else f"- {p}"
            for p in (_texte_propre(x) for x in puces) if p
        ))
    for source in sources:
        source = source.replace("\r\n", "\n")
        position = 0
        for trouve in _RE_BLOC.finditer(source):
            _lire_texte(source[position:trouve.start()], flux, visuels)
            code = trouve.group("code")
            if code is not None:
                flux.extend(_paragraphe([_morceau(l or " ", code=True)], code=True)
                            for l in code.rstrip("\n").split("\n"))
            else:
                formule = trouve.group("d") or trouve.group("c") or trouve.group("e")
                flux.extend({"genre": "formule", "latex": l} for l in lignes_de_formule(formule))
            position = trouve.end()
        _lire_texte(source[position:], flux, visuels)

    if isinstance(diapositive.get("tableau"), dict):
        visuels.append({"genre": "tableau", "donnees": diapositive["tableau"]})
    if isinstance(diapositive.get("graphique"), dict):
        visuels.append({"genre": "graphique", "donnees": diapositive["graphique"]})
    images = diapositive.get("images")
    images = list(images) if isinstance(images, (list, tuple)) else []
    if diapositive.get("image"):
        images.insert(0, diapositive["image"])
    for image in images:
        donnees = image if isinstance(image, dict) else {"url": image}
        url = _texte_propre(donnees.get("url"))
        if url:
            reglages, ignores = _reglages_image(donnees)
            visuels.append({"genre": "image", "url": url, "legende": _texte_propre(donnees.get("legende")),
                            "reglages": reglages, "ignores": ignores})
    return flux, visuels


def _telecharger(url: str, octets_max: int) -> bytes:
    """Récupère un fichier public, protégé contre les adresses internes, avec un plafond de taille."""
    from core import requests_externe_sur
    from core.securite_url import valider_url_externe

    valider_url_externe(url)
    reponse = requests_externe_sur.get(
        url, timeout=PARAMETRES["image_delai_s"], stream=True,
        headers={"User-Agent": "Mozilla/5.0 (compatible; Classinus/1.0)"},
    )
    reponse.raise_for_status()
    contenu = bytearray()
    for bloc in reponse.iter_content(65536):
        contenu.extend(bloc)
        if len(contenu) > octets_max:
            raise ValueError("fichier trop lourd")
    return bytes(contenu)


def lire_presentation(url: str) -> bytes:
    """Récupère la présentation à compléter."""
    return _telecharger(url.strip(), PARAMETRES["presentation_octets_max"])


def _octets_image(url: str) -> bytes:
    """Octets d'une image : adresse publique, ou image intégrée (data:image/...;base64,...)."""
    if url.lower().startswith("data:image/"):
        entete, _, donnees = url.partition(",")
        if ";base64" not in entete.lower() or len(donnees) > PARAMETRES["image_octets_max"] * 4 // 3 + 8:
            raise ValueError("image intégrée illisible ou trop lourde")
        return base64.b64decode(donnees, validate=False)
    return _telecharger(url, PARAMETRES["image_octets_max"])


def _telecharger_image(url: str):
    """Renvoie (octets, largeur, hauteur) d'une image lisible par PowerPoint, ou None."""
    try:
        from PIL import Image, ImageOps

        image = ImageOps.exif_transpose(Image.open(io.BytesIO(_octets_image(url))))
        image.thumbnail((PARAMETRES["image_pixels_max"],) * 2)
        flux = io.BytesIO()
        if image.mode in ("RGBA", "LA", "P"):
            image.convert("RGBA").save(flux, "PNG")
        else:
            image.convert("RGB").save(flux, "JPEG", quality=88)
        return flux.getvalue(), image.width, image.height
    except Exception as e:
        logging.warning(f"Image non ajoutée à la présentation ({url[:80]}) : {e}")
        return None


# --- Mesure et pagination --------------------------------------------------

def _lignes_necessaires(texte: str, taille_pt: int, largeur_po: float, facteur: float = 0) -> int:
    facteur = facteur or PARAMETRES["facteur_largeur_caractere"]
    par_ligne = max(1, int(largeur_po * 72 / (taille_pt * facteur)))
    return sum(max(1, math.ceil(len(l) / par_ligne)) for l in (texte.split("\n") or [""]))


def _hauteur_element(element: dict, taille_pt: int, largeur_po: float) -> float:
    espace = PARAMETRES["espace_apres_pt"] / 72
    if element["genre"] == "formule":
        return element["hauteur"] * min(1.0, taille_pt / element["taille"]) + espace
    if element["code"]:
        taille = min(taille_pt, PARAMETRES["taille_code_pt"])
        return _lignes_necessaires(_brut(element["morceaux"]), taille, largeur_po, 0.6) * taille * PARAMETRES["interligne"] / 72
    utile = largeur_po - PARAMETRES["retrait_puce_po"] * (element["retrait"] + (1 if element["puce"] else 0))
    nombre = _lignes_necessaires(_brut(element["morceaux"]), taille_pt, utile)
    return nombre * taille_pt * PARAMETRES["interligne"] / 72 + espace


def _couper_paragraphe(element: dict, taille_pt: int, largeur_po: float, hauteur_po: float) -> list:
    """Un paragraphe plus haut qu'une page entière est coupé entre deux mots."""
    if element["genre"] != "paragraphe" or _hauteur_element(element, taille_pt, largeur_po) <= hauteur_po:
        return [element]
    par_ligne = int(largeur_po * 72 / (taille_pt * PARAMETRES["facteur_largeur_caractere"]))
    lignes = int(hauteur_po * 72 / (taille_pt * PARAMETRES["interligne"])) - 1
    limite = max(80, par_ligne * max(1, lignes))
    parties, courant, longueur = [], [], 0
    for morceau in element["morceaux"]:
        for mot in re.findall(r"\S+\s*|\s+", morceau["t"]):
            if courant and longueur + len(mot) > limite:
                parties.append(courant)
                courant, longueur = [], 0
            courant.append({**morceau, "t": mot})
            longueur += len(mot)
    parties.append(courant)
    return [{**element, "morceaux": p, "puce": element["puce"] if n == 0 else None} for n, p in enumerate(parties)]


def _paginer(flux: list, largeur_po: float, hauteur_po: float, taille_imposee: int = 0):
    """Renvoie (taille de police, pages). La plus grande taille qui tient sur une page, sinon plusieurs pages."""
    if not flux:
        return taille_imposee or PARAMETRES["tailles_corps_pt"][-1], []
    for taille in ([taille_imposee] if taille_imposee else PARAMETRES["tailles_corps_pt"]):
        if sum(_hauteur_element(e, taille, largeur_po) for e in flux) <= hauteur_po:
            return taille, [flux]
    taille = taille_imposee or PARAMETRES["taille_pagination_pt"]
    pages, courante, occupee = [], [], 0.0
    for element in flux:
        for partie in _couper_paragraphe(element, taille, largeur_po, hauteur_po):
            hauteur = _hauteur_element(partie, taille, largeur_po)
            if courante and occupee + hauteur > hauteur_po:
                pages.append(courante)
                courante, occupee = [], 0.0
            courante.append(partie)
            occupee += hauteur
    pages.append(courante)
    return taille, pages


def _partager_colonnes(flux: list, taille: int, largeur_col: float, hauteur_po: float):
    """Coupe le texte en deux colonnes équilibrées qui tiennent chacune sur une page, ou renvoie None."""
    hauteurs = [_hauteur_element(e, taille, largeur_col) for e in flux]
    meilleur = None
    for coupe in range(1, len(flux)):
        gauche, droite = sum(hauteurs[:coupe]), sum(hauteurs[coupe:])
        if max(gauche, droite) <= hauteur_po and (meilleur is None or max(gauche, droite) < meilleur[0]):
            meilleur = (max(gauche, droite), coupe)
    return (flux[:meilleur[1]], flux[meilleur[1]:]) if meilleur else None


def _extra_espace(elements: list, taille: int, largeur_po: float, hauteur_po: float) -> float:
    """Espace en plus (en points) à mettre entre les paragraphes pour que peu de texte n'écrase pas la page."""
    paragraphes = [e for e in elements if e["genre"] == "paragraphe" and not e["code"]]
    if len(paragraphes) < 2:
        return 0.0
    reste = hauteur_po * PARAMETRES["remplissage_vertical"] - sum(_hauteur_element(e, taille, largeur_po) for e in elements)
    if reste <= 0:
        return 0.0
    return min(reste / len(paragraphes) * 72, PARAMETRES["espace_apres_pt"] * (PARAMETRES["espace_apres_max_facteur"] - 1))


def _largeurs_colonnes(lignes: list, largeur_po: float) -> list:
    poids = [min(40, max(6, max(len(l[c]) for l in lignes))) for c in range(len(lignes[0]))]
    return [largeur_po * p / sum(poids) for p in poids]


def _hauteur_ligne(cellules: list, largeurs: list, taille_pt: int) -> float:
    nombre = max(_lignes_necessaires(c, taille_pt, max(0.3, l - 0.2), 0.52) for c, l in zip(cellules, largeurs))
    return nombre * taille_pt * PARAMETRES["interligne"] / 72 + 0.12


def _pages_de_tableau(donnees: dict, largeur_po: float, hauteur_po: float) -> list:
    """Découpe un tableau en pages (colonnes puis lignes), l'en-tête étant répété. [] s'il est inutilisable."""
    en_tetes, lignes = donnees.get("en_tetes"), donnees.get("lignes")
    if not isinstance(en_tetes, list) or not en_tetes or not isinstance(lignes, list):
        return []
    toutes = [[_brut(_morceaux(_texte_propre(c))) for c in en_tetes]]
    for ligne in lignes:
        cellules = list(ligne) if isinstance(ligne, (list, tuple)) else [ligne]
        toutes.append([_brut(_morceaux(_texte_propre(c))) for c in cellules])
    colonnes_total = max(len(l) for l in toutes)
    toutes = [(l + [""] * colonnes_total)[:colonnes_total] for l in toutes]

    maximum = PARAMETRES["colonnes_max_par_tableau"]
    groupes = [list(range(colonnes_total))]
    if colonnes_total > maximum:  # la première colonne sert de repère sur chaque page
        groupes = [[0] + list(range(d, min(d + maximum - 1, colonnes_total)))
                   for d in range(1, colonnes_total, maximum - 1)]

    pages = []
    for colonnes in groupes:
        partie = [[l[c] for c in colonnes] for l in toutes]
        largeurs = _largeurs_colonnes(partie, largeur_po)
        for taille in PARAMETRES["tailles_tableau_pt"]:
            if sum(_hauteur_ligne(l, largeurs, taille) for l in partie) <= hauteur_po:
                break
        entete, courante = partie[0], []
        occupee = _hauteur_ligne(entete, largeurs, taille)
        for ligne in partie[1:]:
            hauteur = _hauteur_ligne(ligne, largeurs, taille)
            if courante and occupee + hauteur > hauteur_po:
                pages.append({"lignes": [entete] + courante, "largeurs": largeurs, "taille": taille})
                courante, occupee = [], _hauteur_ligne(entete, largeurs, taille)
            courante.append(ligne)
            occupee += hauteur
        pages.append({"lignes": [entete] + courante, "largeurs": largeurs, "taille": taille})
    return pages


def _donnees_graphique(donnees: dict):
    """Valide le graphique demandé. Renvoie (type, données) ou None si les données sont inutilisables."""
    type_graphique = _TYPES_GRAPHIQUE.get(_texte_propre(donnees.get("type")).lower())
    categories = donnees.get("categories")
    series = donnees.get("series")
    if type_graphique is None or not isinstance(categories, list) or not categories or not isinstance(series, list) or not series:
        return None
    jeu = CategoryChartData()
    jeu.categories = [_texte_propre(c) for c in categories]
    for rang, serie in enumerate(series):
        valeurs = serie.get("valeurs") if isinstance(serie, dict) else None
        if not isinstance(valeurs, list) or len(valeurs) != len(categories):
            return None
        try:
            nombres = [float(v) for v in valeurs]
        except (TypeError, ValueError):
            return None
        jeu.add_series(_texte_propre(serie.get("nom")) or str(rang + 1), nombres)
    if type_graphique == XL_CHART_TYPE.PIE and len(series) != 1:
        return None
    return type_graphique, jeu


# --- Dessin ----------------------------------------------------------------

_HERITEE = "heritee"  # valeur de couleur : ne rien écrire, la mise en page fournit la couleur


class _Dessin:
    def __init__(self, presentation, theme: dict, gabarit: dict):
        """`gabarit` : mode, mises en page par rôle et géométrie du texte (core/theme_pptx.py)."""
        self.p = presentation
        self.theme = theme
        self.gabarit = gabarit
        self.mode = gabarit["mode"]
        self.largeur = presentation.slide_width / Inches(1)
        self.hauteur = presentation.slide_height / Inches(1)
        self.marge = gabarit["marge"]
        self.zone = gabarit["zone"]
        self.haut_titre = gabarit["haut_titre"]
        self.hauteur_titre = gabarit["hauteur_titre"]
        self.bas_reserve = gabarit["bas_reserve"]
        # Avec un thème (le nôtre ou celui d'un modèle), une couleur du thème s'écrit comme telle sur la diapositive.
        self.couleurs_theme = theme_pptx.table_couleurs(theme) if self.mode != MODE_ANCIEN else {}
        # Langage visuel (core/langages_pptx.py) : il ne s'applique qu'à une présentation faite avec notre thème.
        nom = theme.get("langage") or langages_pptx.CLASSIQUE
        self.struct = self.mode == MODE_CLASSINUS and nom != langages_pptx.CLASSIQUE
        self.lang = langages_pptx.reglages(nom if self.struct else langages_pptx.CLASSIQUE)

    def couleur(self, objet, hexa: str, fixe: bool = False):
        """Pose une couleur : celle du thème si elle y est (elle suivra un changement de thème), sinon en RVB.
        `fixe=True` force le RVB (voile, texte sur une image, graphiques)."""
        theme = None if fixe else self.couleurs_theme.get(str(hexa).upper())
        if theme is not None:
            objet.theme_color = theme
        else:
            objet.rgb = _couleur(hexa)

    def herite(self, couleur):
        """La couleur à écrire sur un titre : aucune avec un thème (le titre prend celle de sa mise en page)."""
        return couleur if self.mode == MODE_ANCIEN else _HERITEE

    def nom_police(self, police=None) -> str:
        """Nom de police à écrire : la police du thème (+mj-lt, +mn-lt) avec un thème, pour qu'elle suive ses changements."""
        nom = police or self.theme["police"]
        if self.mode == MODE_ANCIEN:
            return nom
        if police and nom == self.theme["police_titre"]:
            return "+mj-lt"
        if nom == self.theme["police"]:
            return "+mn-lt"
        return nom

    def tailles_titre(self) -> list:
        """Tailles essayées pour un titre de diapositive. Avec un modèle, celle du modèle passe avant."""
        tailles = list(PARAMETRES["tailles_titre_pt"])
        if self.mode == MODE_MODELE:
            heritee = theme_pptx.taille_titre_heritee(self.gabarit["layouts"]["contenu"])
            if heritee:
                tailles = [heritee] + [t for t in tailles if t < heritee]
        return tailles

    def style(self, execution, taille, couleur=None, gras=False, police=None, fixe=False):
        execution.font.name = self.nom_police(police)
        execution.font.size = Pt(taille)
        if gras is not None:
            execution.font.bold = gras
        if couleur != _HERITEE:
            self.couleur(execution.font.color, couleur or self.theme["texte"], fixe)

    def forme(self, diapositive, genre, gauche, haut, largeur, hauteur, couleur, fixe: bool = False):
        forme = diapositive.shapes.add_shape(genre, Inches(gauche), Inches(haut), Inches(largeur), Inches(hauteur))
        forme.fill.solid()
        self.couleur(forme.fill.fore_color, couleur, fixe)
        forme.line.fill.background()
        forme.shadow.inherit = False
        return forme

    def zone_texte(self, diapositive, gauche, haut, largeur, hauteur):
        boite = diapositive.shapes.add_textbox(Inches(gauche), Inches(haut), Inches(largeur), Inches(hauteur))
        cadre = boite.text_frame
        cadre.word_wrap = True
        cadre.auto_size = MSO_AUTO_SIZE.NONE
        return boite, cadre

    def ligne(self, diapositive, texte, gauche, haut, largeur, hauteur, taille, couleur=None,
              gras=False, police=None, alignement=None, fixe=False):
        _, cadre = self.zone_texte(diapositive, gauche, haut, largeur, hauteur)
        paragraphe = cadre.paragraphs[0]
        if alignement is not None:
            paragraphe.alignment = alignement
        execution = paragraphe.add_run()
        execution.text = texte
        self.style(execution, taille, couleur, gras, police, fixe)

    def nouvelle(self, fond: str, numerotee: bool = True, role: str = "contenu"):
        """Diapositive avec un vrai titre PowerPoint (plan, accessibilité).
        `role` : couverture, section ou contenu. Avec un thème, la mise en page du rôle porte le fond et le décor."""
        if self.mode == MODE_ANCIEN:
            disposition = self.gabarit["layouts"]["contenu"]
        else:
            disposition = self.gabarit["layouts"].get(role) or self.gabarit["layouts"]["contenu"]
        diapositive = self.p.slides.add_slide(disposition)
        gardes = [PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE]
        if role == "couverture" and self.mode != MODE_ANCIEN:
            gardes.append(PP_PLACEHOLDER.SUBTITLE)
        for emplacement in list(diapositive.placeholders):
            if emplacement.placeholder_format.type not in gardes:
                emplacement._element.getparent().remove(emplacement._element)
        if self.mode == MODE_ANCIEN:
            remplissage = diapositive.background.fill
            remplissage.solid()
            remplissage.fore_color.rgb = _couleur(fond)
        if not numerotee:
            diapositive._element.cSld.set("name", _NOM_HORS_NUMERO)
        return diapositive

    def titre(self, diapositive, texte, gauche, haut, largeur, hauteur, taille, couleur,
              ancrage=MSO_ANCHOR.MIDDLE, fixe: bool = False, alignement=PP_ALIGN.LEFT):
        """Écrit le titre. `gauche` None : la place vient de la mise en page. `couleur` _HERITEE : celle de la mise en page."""
        forme = diapositive.shapes.title
        if forme is None:
            forme, _ = self.zone_texte(diapositive, gauche or 0, haut or 0, largeur or self.zone, hauteur or 1)
        if gauche is not None:
            forme.left, forme.top, forme.width, forme.height = Inches(gauche), Inches(haut), Inches(largeur), Inches(hauteur)
        cadre = forme.text_frame
        cadre.word_wrap = True
        cadre.auto_size = MSO_AUTO_SIZE.NONE
        if ancrage is not None:
            cadre.vertical_anchor = ancrage
        cadre.text = ""
        paragraphe = cadre.paragraphs[0]
        if self.mode != MODE_MODELE:
            paragraphe.alignment = alignement
            paragraphe.line_spacing = 1.0
        execution = paragraphe.add_run()
        execution.text = texte
        gras = None if self.mode == MODE_MODELE else True
        self.style(execution, taille, couleur, gras, self.theme["police_titre"], fixe)

    @staticmethod
    def _derriere(diapositive, forme) -> None:
        """Envoie une forme au fond de la diapositive, sous le texte déjà posé."""
        arbre = diapositive.shapes._spTree
        arbre.remove(forme._element)
        arbre.insert(2, forme._element)

    def _contour(self, diapositive, gauche, haut, largeur, hauteur, couleur, epaisseur_pt: float = 1.5,
                 genre=MSO_SHAPE.RECTANGLE):
        """Forme sans remplissage, cernée d'un trait."""
        forme = diapositive.shapes.add_shape(genre, Inches(gauche), Inches(haut), Inches(largeur), Inches(hauteur))
        forme.fill.background()
        forme.line.color.rgb = _couleur(couleur)
        forme.line.width = Pt(epaisseur_pt)
        forme.shadow.inherit = False
        return forme

    def _trait_couverture(self) -> str:
        """Couleur d'ornement visible sur le fond de couverture : l'accent, sinon une teinte du texte."""
        t = self.theme
        fond, accent = t["couverture_fond"], t["accent"]
        ecart = sum(abs(int(fond[i:i + 2], 16) - int(accent[i:i + 2], 16)) for i in (0, 2, 4))
        return accent if ecart > 140 else melange(fond, t["couverture_texte"], 0.55)

    def _decor_langage(self, diapositive, genre: str) -> None:
        """Décor de couverture des langages visuels (core/langages_pptx.py)."""
        t = self.theme
        trait = self._trait_couverture()
        clair = melange(t["couverture_fond"], t["couverture_texte"], 0.12)
        largeur, hauteur = self.largeur, self.hauteur
        if genre == "centre":
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, largeur / 2 - 0.9, 1.45, 1.8, 0.07, trait)
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, largeur / 2 - 0.45, hauteur - 1.1, 0.9, 0.07, trait)
        elif genre == "cadre":
            self._contour(diapositive, 0.4, 0.4, largeur - 0.8, hauteur - 0.8, melange(t["couverture_fond"], t["couverture_texte"], 0.55), 1.5)
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, largeur / 2 - 0.14, 0.26, 0.28, 0.28, trait)
        elif genre == "panneau":
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, 0, largeur * 0.42, hauteur, trait if trait == t["accent"] else clair)
            self.forme(diapositive, MSO_SHAPE.OVAL, -1.3, hauteur - 3.2, 3.6, 3.6, clair if trait == t["accent"] else melange(t["couverture_fond"], t["couverture_texte"], 0.2))
            self.forme(diapositive, MSO_SHAPE.OVAL, largeur * 0.42 - 1.0, -1.0, 2.0, 2.0, melange(t["couverture_fond"], t["couverture_texte"], 0.18))
        elif genre == "bandeau":
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, 1.7, largeur, 4.3, clair)
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, 1.7, 0.5, 4.3, trait)
        elif genre == "bas":
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, 0, largeur, 1.0, trait)
            for n in range(4):
                self.forme(diapositive, MSO_SHAPE.RECTANGLE, largeur - 0.9 - n * 0.35, 1.3, 0.2, 0.2,
                           trait if n == 0 else melange(t["couverture_fond"], t["couverture_texte"], 0.3))

    def decor(self, diapositive):
        t = self.theme
        genre = langages_pptx.reglages(t.get("langage") or langages_pptx.CLASSIQUE)["couverture"]
        if genre != "gauche":
            self._decor_langage(diapositive, genre)
            return
        if t["decor"] == "cercles":
            clair = melange(t["couverture_fond"], t["couverture_texte"], 0.16)
            self.forme(diapositive, MSO_SHAPE.OVAL, self.largeur - 3.6, -1.4, 5.0, 5.0, clair)
            self.forme(diapositive, MSO_SHAPE.OVAL, self.largeur - 2.0, self.hauteur - 2.2, 1.4, 1.4, clair)
        elif t["decor"] == "bande":
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, 0, 0.28, self.hauteur, t["accent"])
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, self.hauteur - 0.28, self.largeur, 0.28, t["accent"])
        elif t["decor"] == "angle":
            clair = melange(t["couverture_fond"], t["couverture_texte"], 0.14)
            triangle = self.forme(diapositive, MSO_SHAPE.RIGHT_TRIANGLE, 0, self.hauteur * 0.45, self.largeur * 0.4, self.hauteur * 0.55, clair)
            triangle.rotation = 0
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.largeur - 0.28, 0, 0.28, self.hauteur, t["accent"])
        elif t["decor"] == "pastilles":
            for n in range(5):
                self.forme(diapositive, MSO_SHAPE.OVAL, self.marge + 0.4 + n * 0.42, 1.3, 0.24, 0.24,
                           t["accent"] if n == 0 else melange(t["couverture_fond"], t["couverture_texte"], 0.3))
        elif t["decor"] == "double":
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.marge + 0.4, 1.25, 2.2, 0.06, t["accent"])
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.marge + 0.4, 1.4, 1.2, 0.06, melange(t["couverture_fond"], t["couverture_texte"], 0.5))
        else:
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.marge + 0.4, 1.3, 1.6, 0.1, t["accent"])

    def couverture(self, titre: str, sous_titre: str = "", section: bool = False):
        """Page d'ouverture ou de section."""
        t = self.theme
        role = "section" if section else "couverture"
        diapositive = self.nouvelle(t["couverture_fond"], numerotee=False, role=role)
        tailles = PARAMETRES["taille_titre_couverture_pt"]
        if self.mode == MODE_ANCIEN:
            self.decor(diapositive)
            gauche, largeur = self.marge + 0.3, self.largeur * 0.68
            taille = next((s for s in tailles if _lignes_necessaires(titre, s, largeur, 0.55) <= 3), tailles[-1])
            self.titre(diapositive, titre, gauche, 1.7, largeur, 2.6, taille, t["couverture_texte"], MSO_ANCHOR.BOTTOM)
            if sous_titre:
                self.ligne(diapositive, sous_titre, gauche, 4.55, largeur, 1.6,
                           PARAMETRES["taille_sous_titre_pt"], t["couverture_texte"])
            return diapositive
        # Avec un thème, la mise en page porte le fond, le décor et la place : la diapositive n'écrit que le texte.
        place = langages_pptx.placement_couverture(t.get("langage") if self.struct else "", PARAMETRES, self.largeur, self.hauteur)
        largeur = place["largeur"]
        taille = next((s for s in tailles if _lignes_necessaires(titre, s, largeur, 0.55) <= 3), tailles[-1])
        centre = place["alignement"] == "ctr"
        self.titre(diapositive, titre, None, None, None, None, taille, _HERITEE, None,
                   alignement=PP_ALIGN.CENTER if centre else PP_ALIGN.LEFT)
        sous_titre_ph = next((e for e in diapositive.placeholders
                              if e.placeholder_format.type == PP_PLACEHOLDER.SUBTITLE), None)
        if sous_titre_ph is not None and not sous_titre:
            sous_titre_ph._element.getparent().remove(sous_titre_ph._element)
        elif sous_titre and sous_titre_ph is not None:
            cadre = sous_titre_ph.text_frame
            cadre.text = ""
            execution = cadre.paragraphs[0].add_run()
            execution.text = sous_titre
            self.style(execution, PARAMETRES["taille_sous_titre_pt"], _HERITEE, None, t["police"])
        elif sous_titre:
            self.ligne(diapositive, sous_titre, place["gauche"], place["haut_sous"], largeur, place["hauteur_sous"],
                       PARAMETRES["taille_sous_titre_pt"], t["couverture_texte"], fixe=True,
                       alignement=PP_ALIGN.CENTER if centre else None)
        return diapositive

    def geometrie_titre(self, titre: str) -> tuple:
        """(taille, hauteur du titre, haut de la zone libre), pour qu'un titre long ne touche rien."""
        tailles = self.tailles_titre()
        taille = next((s for s in tailles if _lignes_necessaires(titre, s, self.zone, 0.55) <= 1), None)
        if taille is None:
            taille = next((s for s in tailles[1:] if _lignes_necessaires(titre, s, self.zone, 0.55) <= 2), tailles[-1])
        lignes = _lignes_necessaires(titre, taille, self.zone, 0.55)
        hauteur = max(self.hauteur_titre, lignes * taille * PARAMETRES["interligne"] / 72 + 0.2)
        barre = 0 if self.mode == MODE_MODELE else PARAMETRES["hauteur_barre_po"]
        if self.struct:
            barre = self._regles_entete()[1]
        return taille, hauteur, self.haut_titre + hauteur + barre + PARAMETRES["espace_corps_po"]

    def _regles_entete(self) -> tuple:
        """(retrait du titre à gauche, hauteur prise sous le titre) selon le langage visuel."""
        genre = self.lang["entete"]
        barre = PARAMETRES["hauteur_barre_po"]
        return {"souligne": (0.0, barre), "bandeau": (0.0, 0.12), "lateral": (0.3, 0.0), "centre": (0.0, barre),
                "epure": (0.38, 0.0), "onglet": (0.0, 0.0)}.get(genre, (0.0, barre))

    def _decor_contenu(self, diapositive) -> None:
        """Ornement autour du texte d'une diapositive de contenu, posé derrière lui."""
        t = self.theme
        genre = self.lang["decor_contenu"]
        formes = []
        if genre == "marge":
            formes.append(self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, 0, 0.22, self.hauteur, t["accent"]))
        elif genre == "pied":
            formes.append(self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, self.hauteur - 0.12, self.largeur, 0.12, t["accent"]))
        elif genre == "cadre":
            formes.append(self._contour(diapositive, 0.18, 0.18, self.largeur - 0.36, self.hauteur - 0.36,
                                        melange(t["fond"], t["accent"], 0.55), 1.25))
        elif genre == "coin":
            formes.append(self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.largeur - 1.1, 0, 1.1, 0.14, t["accent"]))
            formes.append(self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.largeur - 0.14, 0, 0.14, 1.1, t["accent"]))
        for forme in formes:
            self._derriere(diapositive, forme)

    def entete(self, titre: str):
        """Nouvelle diapositive de contenu. Renvoie (diapositive, haut de la zone libre)."""
        t = self.theme
        diapositive = self.nouvelle(t["fond"])
        taille, hauteur, libre = self.geometrie_titre(titre)
        haut = self.haut_titre
        if self.struct:
            return self._entete_langage(diapositive, titre, taille, hauteur, libre)
        if titre:
            self.titre(diapositive, titre, self.marge, haut, self.zone, hauteur, taille, self.herite(t["principale"]))
        elif diapositive.shapes.title is not None:
            element = diapositive.shapes.title._element
            element.getparent().remove(element)
        if self.mode != MODE_MODELE:
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.marge + 0.1, haut + hauteur + 0.04,
                       PARAMETRES["largeur_barre_po"], PARAMETRES["hauteur_barre_po"], t["accent"])
        return diapositive, libre

    def _entete_langage(self, diapositive, titre: str, taille: int, hauteur: float, libre: float):
        """En-tête d'une diapositive de contenu selon le langage visuel. Renvoie (diapositive, haut de la zone libre)."""
        t = self.theme
        genre = self.lang["entete"]
        haut = self.haut_titre
        retrait = self._regles_entete()[0]
        gauche, largeur = self.marge + retrait, self.zone - retrait
        couleur, alignement, fixe = self.herite(t["principale"]), PP_ALIGN.LEFT, False
        ornements = []
        if genre == "bandeau":
            fond_bandeau = t["principale"]
            ornements.append(self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, 0, self.largeur, haut + hauteur + 0.12, fond_bandeau))
            couleur, fixe = _sur(fond_bandeau), True
        elif genre == "lateral":
            ornements.append(self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.marge, haut + 0.08, 0.12, hauteur - 0.16, t["accent"]))
        elif genre == "epure":
            ornements.append(self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.marge, haut + hauteur / 2 - 0.1, 0.2, 0.2, t["accent"]))
        elif genre == "onglet":
            ornements.append(self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, haut + 0.05, 0.3, hauteur - 0.1, t["accent"]))
        elif genre == "centre":
            alignement = PP_ALIGN.CENTER
            ornements.append(self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.largeur / 2 - PARAMETRES["largeur_barre_po"] / 2,
                                        haut + hauteur + 0.04, PARAMETRES["largeur_barre_po"], PARAMETRES["hauteur_barre_po"], t["accent"]))
        else:
            ornements.append(self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.marge + 0.1, haut + hauteur + 0.04,
                                        PARAMETRES["largeur_barre_po"], PARAMETRES["hauteur_barre_po"], t["accent"]))
        if titre:
            self.titre(diapositive, titre, gauche, haut, largeur, hauteur, taille, couleur, fixe=fixe, alignement=alignement)
        elif diapositive.shapes.title is not None:
            element = diapositive.shapes.title._element
            element.getparent().remove(element)
        for forme in ornements:
            self._derriere(diapositive, forme)
        self._decor_contenu(diapositive)
        return diapositive, libre

    def hauteur_libre(self, haut: float) -> float:
        return self.hauteur - haut - self.bas_reserve

    def flux(self, diapositive, elements: list, gauche: float, haut: float, largeur: float, taille: int, extra_pt: float = 0.0):
        """Écrit les paragraphes et les formules les uns sous les autres, dans l'ordre."""
        groupe: list = []
        y, numero = haut, 0

        def vider():
            nonlocal y, groupe, numero
            if not groupe:
                return
            hauteur = sum(_hauteur_element(e, taille, largeur) for e in groupe) + sum(1 for e in groupe if not e["code"]) * extra_pt / 72
            boite, cadre = self.zone_texte(diapositive, gauche, y, largeur, hauteur)
            if any(e["puce"] for e in groupe):
                boite.name = _NOM_PUCES
            for rang, element in enumerate(groupe):
                paragraphe = cadre.paragraphs[0] if rang == 0 else cadre.add_paragraph()
                paragraphe.line_spacing = 1.0
                paragraphe.space_after = Pt(0 if element["code"] else PARAMETRES["espace_apres_pt"] + extra_pt)
                for morceau in element["morceaux"]:
                    execution = paragraphe.add_run()
                    execution.text = morceau["t"]
                    taille_morceau = min(taille, PARAMETRES["taille_code_pt"]) if element["code"] else taille
                    self.style(execution, taille_morceau, gras=morceau["g"],
                               police=PARAMETRES["police_code"] if morceau["code"] else None)
                    execution.font.italic = morceau["i"]
                    if morceau["niveau"]:
                        execution._r.get_or_add_rPr().set("baseline", "30000" if morceau["niveau"] > 0 else "-25000")
                    if morceau["lien"]:
                        execution.hyperlink.address = morceau["lien"]
                if element["retrait"] == 0:
                    numero = numero + 1 if element["puce"] == "numero" else 0
                if element["puce"]:
                    self.puce(paragraphe, element, max(1, numero))
            y += hauteur
            groupe = []

        for element in elements:
            if element["genre"] == "paragraphe":
                groupe.append(element)
                continue
            vider()
            echelle = min(1.0, taille / element["taille"], largeur / element["largeur"])
            l, h = element["largeur"] * echelle, element["hauteur"] * echelle
            image = diapositive.shapes.add_picture(
                io.BytesIO(element["png"]), Inches(gauche + (largeur - l) / 2), Inches(y), Inches(l), Inches(h))
            image._element.nvPicPr.cNvPr.set("descr", element["latex"])
            y += h + (PARAMETRES["espace_apres_pt"] + extra_pt) / 72
        vider()

    def puce(self, paragraphe, element: dict, numero: int):
        proprietes = paragraphe._p.get_or_add_pPr()
        retrait = PARAMETRES["retrait_puce_po"]
        proprietes.set("marL", str(int(Inches(retrait * (element["retrait"] + 1)))))
        proprietes.set("indent", str(-int(Inches(retrait))))
        couleur = proprietes.makeelement(qn("a:buClr"), {})
        couleur.append(couleur.makeelement(qn("a:srgbClr"), {"val": self.theme["accent"]}))
        proprietes.append(couleur)
        if element["puce"] == "numero" and not element["retrait"]:
            proprietes.append(proprietes.makeelement(qn("a:buAutoNum"), {"type": "arabicPeriod", "startAt": str(numero)}))
        else:
            symbole = self.lang["puces"][1 if element["retrait"] else 0] if self.struct else ("–" if element["retrait"] else "•")
            proprietes.append(proprietes.makeelement(qn("a:buChar"), {"char": symbole}))

    def tableau(self, diapositive, page: dict, gauche: float, haut: float, hauteur_libre: float = 0.0):
        t = self.theme
        lignes, largeurs = page["lignes"], page["largeurs"]
        hauteurs = [_hauteur_ligne(l, largeurs, page["taille"]) for l in lignes]
        cible = hauteur_libre * PARAMETRES["tableau_remplissage"]
        if hauteur_libre and 0 < sum(hauteurs) < cible:
            facteur = min(PARAMETRES["tableau_etirement_max"], cible / sum(hauteurs))
            hauteurs = [h * facteur for h in hauteurs]
        forme = diapositive.shapes.add_table(
            len(lignes), len(largeurs), Inches(gauche), Inches(haut), Inches(sum(largeurs)), Inches(sum(hauteurs)))
        for c, largeur in enumerate(largeurs):
            forme.table.columns[c].width = Inches(largeur)
        for r, cellules in enumerate(lignes):
            forme.table.rows[r].height = Inches(hauteurs[r])
            entete = r == 0
            fond = t["principale"] if entete else (t["zebre"] if r % 2 == 0 else t["fond"])
            for c, texte in enumerate(cellules):
                cellule = forme.table.cell(r, c)
                cellule.margin_top = cellule.margin_bottom = Inches(0.05)
                cellule.text = ""
                cellule.vertical_anchor = MSO_ANCHOR.MIDDLE
                execution = cellule.text_frame.paragraphs[0].add_run()
                execution.text = texte
                self.style(execution, page["taille"], _sur(fond) if entete else t["texte"], entete)
                cellule.fill.solid()
                self.couleur(cellule.fill.fore_color, fond)

    def graphique(self, diapositive, prepare, donnees: dict, gauche, haut, largeur, hauteur):
        t = self.theme
        type_graphique, jeu = prepare
        forme = diapositive.shapes.add_chart(
            type_graphique, Inches(gauche), Inches(haut), Inches(largeur), Inches(hauteur), jeu)
        graphique = forme.chart
        graphique.font.size = Pt(PARAMETRES["taille_graphique_pt"])
        graphique.font.name = t["police"]
        graphique.font.color.rgb = _couleur(t["texte"])
        camembert = type_graphique == XL_CHART_TYPE.PIE
        graphique.has_legend = len(donnees.get("series")) > 1 or camembert
        if graphique.has_legend:
            graphique.legend.position = XL_LEGEND_POSITION.BOTTOM
            graphique.legend.include_in_layout = False
        palette = t["series"]
        if camembert:
            trace = graphique.plots[0]
            trace.has_data_labels = True
            trace.data_labels.number_format = "0%"
            trace.data_labels.number_format_is_linked = False
            trace.data_labels.show_percentage = True
            trace.data_labels.show_value = False
            for n, point in enumerate(trace.series[0].points):
                point.format.fill.solid()
                point.format.fill.fore_color.rgb = _couleur(palette[n % len(palette)])
            return
        for n, serie in enumerate(graphique.plots[0].series):
            couleur = _couleur(palette[n % len(palette)])
            if type_graphique == XL_CHART_TYPE.LINE_MARKERS:
                serie.format.line.color.rgb = couleur
                serie.marker.format.fill.solid()
                serie.marker.format.fill.fore_color.rgb = couleur
            else:
                serie.format.fill.solid()
                serie.format.fill.fore_color.rgb = couleur

    def image(self, diapositive, visuel: dict, gauche, haut, largeur, hauteur):
        contenu, px_l, px_h = visuel["fichier"]
        legende = visuel["legende"]
        echelle = min(largeur / px_l, (hauteur - (0.45 if legende else 0)) / px_h)
        l, h = px_l * echelle, px_h * echelle
        image = diapositive.shapes.add_picture(
            io.BytesIO(contenu), Inches(gauche + (largeur - l) / 2), Inches(haut), Inches(l), Inches(h))
        image._element.nvPicPr.cNvPr.set("descr", legende or visuel["url"][:200])
        if legende:
            self.ligne(diapositive, legende, gauche, haut + h + 0.05, largeur, 0.4, 13,
                       self.theme["discret"], alignement=PP_ALIGN.CENTER)

    def cases(self, position: str, taille: float, haut: float, avec_texte: bool) -> tuple:
        """(case du texte ou None, case de l'image), en pouces, pour une position d'image.

        `taille` est un pourcentage de la zone libre ; avec du texte, il garde toujours sa part minimale."""
        libre = self.hauteur_libre(haut)
        ecart, gauche, zone = PARAMETRES["ecart_po"], self.marge, self.zone
        part = taille / 100
        reste = 1 - PARAMETRES["part_min_texte"]
        if position == "plein":
            return None, (0.0, 0.0, self.largeur, self.hauteur)
        if position == "centre":
            lv, hv = zone * part, libre * part
            return None, (gauche + (zone - lv) / 2, haut + (libre - hv) / 2, lv, hv)
        if position in ("gauche", "droite"):
            lv = min(zone * part, zone * reste - ecart) if avec_texte else zone * part
            x_image = gauche if position == "gauche" else gauche + zone - lv
            image = (x_image, haut, lv, libre)
            if not avec_texte:
                return None, image
            x_texte = gauche + lv + ecart if position == "gauche" else gauche
            return (x_texte, haut, zone - lv - ecart, libre), image
        hv = min(libre * part, libre * reste - ecart) if avec_texte else libre * part
        y_image = haut if position == "haut" else haut + libre - hv
        image = (gauche, y_image, zone, hv)
        if not avec_texte:
            return None, image
        y_texte = haut + hv + ecart if position == "haut" else haut
        return (gauche, y_texte, zone, libre - hv - ecart), image

    def poser_image(self, diapositive, visuel: dict, gauche, haut, largeur, hauteur, remplir: bool) -> tuple:
        """Pose l'image dans la case : rognée pour la remplir, ou entière et centrée. Renvoie sa place réelle."""
        contenu, px_l, px_h = visuel["fichier"]
        description = visuel["legende"] or visuel["url"][:200]
        if remplir:
            echelle = max(largeur / px_l, hauteur / px_h)
            image = diapositive.shapes.add_picture(
                io.BytesIO(contenu), Inches(gauche), Inches(haut), Inches(largeur), Inches(hauteur))
            image.crop_left = image.crop_right = (1 - largeur / (px_l * echelle)) / 2
            image.crop_top = image.crop_bottom = (1 - hauteur / (px_h * echelle)) / 2
            place = (gauche, haut, largeur, hauteur)
        else:
            echelle = min(largeur / px_l, hauteur / px_h)
            l, h = px_l * echelle, px_h * echelle
            place = (gauche + (largeur - l) / 2, haut + (hauteur - h) / 2, l, h)
            image = diapositive.shapes.add_picture(
                io.BytesIO(contenu), Inches(place[0]), Inches(place[1]), Inches(l), Inches(h))
        image._element.nvPicPr.cNvPr.set("descr", description)
        return place

    def texte_sur_image(self, diapositive, place: tuple, titre: str, texte: str) -> None:
        """Titre et/ou phrase au bas de l'image, sur un voile pour rester lisibles."""
        if not (titre or texte):
            return
        t = self.theme
        gauche, haut, largeur, hauteur = place
        marge = PARAMETRES["voile_marge_po"]
        utile = max(1.0, largeur - 2 * marge)
        maximum = hauteur * PARAMETRES["voile_hauteur_max"]
        interligne = PARAMETRES["interligne"]
        taille_titre = h_titre = 0
        if titre:
            tailles = PARAMETRES["tailles_titre_pt"]
            taille_titre = next((s for s in tailles if _lignes_necessaires(titre, s, utile, 0.55) <= 2), tailles[-1])
            h_titre = _lignes_necessaires(titre, taille_titre, utile, 0.55) * taille_titre * interligne / 72 + 0.1
        taille_texte = h_texte = 0
        if texte:
            for taille_texte in PARAMETRES["tailles_texte_dessus_pt"]:
                h_texte = _lignes_necessaires(texte, taille_texte, utile) * taille_texte * interligne / 72 + 0.1
                if h_titre + h_texte + 2 * marge <= maximum:
                    break
        total = min(hauteur, h_titre + h_texte + 2 * marge)
        haut_voile = haut + hauteur - total
        voile = self.forme(diapositive, MSO_SHAPE.RECTANGLE, gauche, haut_voile, largeur, total, t["couverture_fond"],
                           fixe=True)
        couleur = voile._element.spPr.find(qn("a:solidFill")).find(qn("a:srgbClr"))
        etree.SubElement(couleur, qn("a:alpha")).set("val", str(int(PARAMETRES["voile_opacite"] * 100000)))
        y = haut_voile + marge
        if titre:
            self.titre(diapositive, titre, gauche + marge, y, utile, h_titre, taille_titre,
                       t["couverture_texte"], MSO_ANCHOR.TOP, fixe=True)
            # Le titre de la diapositive était là avant l'image : il revient devant elle.
            if diapositive.shapes.title is not None:
                element = diapositive.shapes.title._element
                arbre = element.getparent()
                arbre.remove(element)
                arbre.append(element)
            y += h_titre
        if texte:
            self.ligne(diapositive, texte, gauche + marge, y, utile, h_texte, taille_texte, t["couverture_texte"],
                       fixe=True)

    def image_reglee(self, diapositive, visuel: dict, gauche, haut, largeur, hauteur):
        """Image avec des réglages de l'IA : cadrage, légende sous l'image, texte par-dessus."""
        reglages = visuel.get("reglages") or {}
        legende = visuel["legende"]
        reserve = 0.45 if legende else 0.0
        place = self.poser_image(diapositive, visuel, gauche, haut, largeur, hauteur - reserve,
                                 reglages.get("cadrage") == "remplir")
        if legende:
            self.ligne(diapositive, legende, gauche, place[1] + place[3] + 0.05, largeur, 0.4, 13,
                       self.theme["discret"], alignement=PP_ALIGN.CENTER)
        self.texte_sur_image(diapositive, place, "", reglages.get("texte", ""))

    def plein_cadre(self, titre: str, visuel: dict, notes: str):
        """Image sur toute la diapositive, avec le titre et la phrase demandés sur un voile."""
        reglages = visuel.get("reglages") or {}
        diapositive = self.nouvelle(self.theme["fond"], numerotee=False)
        place = self.poser_image(diapositive, visuel, 0.0, 0.0, self.largeur, self.hauteur,
                                 reglages.get("cadrage", "remplir") == "remplir")
        if not titre and diapositive.shapes.title is not None:
            element = diapositive.shapes.title._element
            element.getparent().remove(element)
        self.texte_sur_image(diapositive, (0.0, 0.0, self.largeur, self.hauteur), titre, reglages.get("texte", ""))
        if notes:
            diapositive.notes_slide.notes_text_frame.text = notes
        return diapositive

    def visuel(self, diapositive, visuel: dict, gauche, haut, largeur, hauteur):
        if visuel["genre"] == "tableau":
            self.tableau(diapositive, visuel["page"], gauche, haut, hauteur)
        elif visuel["genre"] == "graphique":
            self.graphique(diapositive, visuel["prepare"], visuel["donnees"], gauche, haut, largeur, hauteur)
        elif visuel.get("reglages"):
            self.image_reglee(diapositive, visuel, gauche, haut, largeur, hauteur)
        else:
            self.image(diapositive, visuel, gauche, haut, largeur, hauteur)

    def contenu(self, titre: str, flux: list, visuels: list, notes: str):
        """Répartit une diapositive demandée sur autant de pages que nécessaire."""
        haut_plan = self.geometrie_titre(f"{titre} (10/10)".strip())[2]
        hauteur = self.hauteur_libre(haut_plan)
        # Image en plein cadre : une diapositive à elle, avant les pages de texte.
        pleins = [{"plein": v} for v in visuels if _reglages_de(v).get("position") == "plein"]
        visuels = [v for v in visuels if _reglages_de(v).get("position") != "plein"]
        plan = []  # un dictionnaire par page : page, colonnes, taille, visuel, lt (largeur du texte), lv (du visuel)
        taille = PARAMETRES["tailles_corps_pt"][-1]

        # Peu de texte : le premier visuel se place à côté, les suivants ont leur propre page.
        if flux and visuels:
            premier = visuels[0]
            reglages = _reglages_de(premier)
            position = _position_image(reglages, True)
            largeur_texte = self.zone * PARAMETRES["part_texte_avec_visuel"]
            largeur_visuel = self.zone - largeur_texte - PARAMETRES["ecart_po"]
            hauteur_texte = hauteur
            if position and position != "centre":
                case_texte, case_image = self.cases(position, _taille_image(reglages, position), haut_plan, True)
                largeur_texte, hauteur_texte, largeur_visuel = case_texte[2], case_texte[3], case_image[2]
            taille, pages = _paginer(flux, largeur_texte, hauteur_texte)
            prets = [premier]
            if premier["genre"] == "tableau":
                decoupe = _pages_de_tableau(premier["donnees"], largeur_visuel, hauteur)
                tient = len(decoupe) == 1 and len(decoupe[0]["largeurs"]) <= 4
                prets = [{**premier, "page": decoupe[0]}] if tient else []
            if len(pages) == 1 and prets and position != "centre":
                entree = {"page": flux, "taille": taille, "visuel": prets[0], "lt": largeur_texte, "lv": largeur_visuel}
                if position:
                    entree.update(position=position, taille_img=_taille_image(reglages, position))
                plan.append(entree)

        restants = visuels[1:] if plan else visuels
        if not plan:
            taille, pages = _paginer(flux, self.zone, hauteur)
            deux = self.deux_colonnes(flux, taille, pages, hauteur)
            if deux:
                plan.append({"colonnes": deux[1], "taille": deux[0], "visuel": None, "lt": self.zone, "lv": 0})
            else:
                plan += [{"page": page, "taille": taille, "visuel": None, "lt": self.zone, "lv": 0} for page in pages]
        for visuel in restants:
            if visuel["genre"] == "tableau":
                plan += [{"taille": taille, "visuel": {**visuel, "page": p}, "lt": 0, "lv": self.zone}
                         for p in _pages_de_tableau(visuel["donnees"], self.zone, hauteur)]
            else:
                entree = {"taille": taille, "visuel": visuel, "lt": 0, "lv": self.zone}
                reglages = _reglages_de(visuel)
                position = _position_image(reglages, False)
                if position:
                    entree.update(position=position, taille_img=_taille_image(reglages, position))
                plan.append(entree)
        plan = pleins + plan
        # Toutes les images demandées ont échoué : le titre et les notes restent.
        plan = plan or [{"taille": 0, "visuel": None, "lt": self.zone, "lv": 0}]

        pages_de_texte = sum(1 for entree in plan if not entree.get("plein"))
        numero = 0
        for entree in plan:
            if entree.get("plein"):
                self.plein_cadre(titre, entree["plein"], notes)
                notes = ""
                continue
            numero += 1
            suffixe = f" ({numero}/{pages_de_texte})" if pages_de_texte > 1 else ""
            diapositive, haut = self.entete(f"{titre}{suffixe}".strip())
            page, taille, largeur_texte = entree.get("page"), entree["taille"], entree["lt"]
            case_texte = case_image = None
            if entree.get("position"):
                case_texte, case_image = self.cases(entree["position"], entree["taille_img"], haut, bool(page))
            if entree.get("colonnes"):
                largeur_col = (self.zone - PARAMETRES["ecart_colonnes_po"]) / 2
                for n, colonne in enumerate(entree["colonnes"]):
                    self.flux(diapositive, colonne, self.marge + n * (largeur_col + PARAMETRES["ecart_colonnes_po"]),
                              haut, largeur_col, taille)
            elif page and case_texte:
                gauche, haut_texte, largeur_case, hauteur_case = case_texte
                extra = _extra_espace(page, taille, largeur_case, hauteur_case)
                self.flux(diapositive, page, gauche, haut_texte, largeur_case, taille, extra)
            elif page:
                extra = 0.0 if entree["visuel"] is None and pages_de_texte > 1 else _extra_espace(page, taille, largeur_texte, self.hauteur_libre(haut))
                self.flux(diapositive, page, self.marge, haut, largeur_texte, taille, extra)
            if entree["visuel"]:
                if case_image:
                    self.visuel(diapositive, entree["visuel"], *case_image)
                else:
                    gauche = self.marge + (largeur_texte + PARAMETRES["ecart_po"] if page else 0)
                    self.visuel(diapositive, entree["visuel"], gauche, haut, entree["lv"], self.hauteur_libre(haut))
            if notes and numero == 1:
                diapositive.notes_slide.notes_text_frame.text = notes
                notes = ""

    def deux_colonnes(self, flux: list, taille: int, pages: list, hauteur: float):
        """Un long texte tient souvent en deux colonnes, en plus gros, au lieu de plusieurs pages."""
        if not flux or (len(pages) <= 1 and taille >= PARAMETRES["taille_min_une_colonne_pt"]):
            return None
        largeur_col = (self.zone - PARAMETRES["ecart_colonnes_po"]) / 2
        for essai in PARAMETRES["tailles_corps_pt"]:
            if essai < PARAMETRES["taille_min_deux_colonnes_pt"]:
                break
            coupe = _partager_colonnes(flux, essai, largeur_col, hauteur)
            if coupe and (len(pages) > 1 or essai > taille):
                return essai, coupe
        return None

    def colonnes(self, titre: str, colonnes: list, notes: str) -> object:
        """Diapositive à 2 ou 3 colonnes, chacune avec un intertitre facultatif. Renvoie la première diapositive."""
        n = len(colonnes)
        ecart = PARAMETRES["ecart_colonnes_po"]
        largeur_col = (self.zone - ecart * (n - 1)) / n
        avec_tete = any(c["titre"] for c in colonnes)
        tete = PARAMETRES["hauteur_entete_colonne_po"] if avec_tete else 0.0
        hauteur = self.hauteur_libre(self.geometrie_titre(f"{titre} (10/10)".strip())[2]) - tete
        taille = min(_paginer(c["flux"], largeur_col, hauteur)[0] for c in colonnes)
        pages = [_paginer(c["flux"], largeur_col, hauteur, taille)[1] for c in colonnes]
        total = max([len(p) for p in pages] + [1])
        extra = min((_extra_espace(c["flux"], taille, largeur_col, hauteur) for c in colonnes), default=0.0)
        premiere = None
        for rang in range(total):
            suffixe = f" ({rang + 1}/{total})" if total > 1 else ""
            diapositive, haut = self.entete(f"{titre}{suffixe}".strip())
            premiere = premiere or diapositive
            for i, colonne in enumerate(colonnes):
                gauche = self.marge + i * (largeur_col + ecart)
                if colonne["titre"]:
                    self.ligne(diapositive, colonne["titre"], gauche, haut, largeur_col, tete,
                               PARAMETRES["taille_entete_colonne_pt"], self.theme["accent"], True, self.theme["police_titre"])
                if rang < len(pages[i]):
                    self.flux(diapositive, pages[i][rang], gauche, haut + tete, largeur_col, taille,
                              extra if total == 1 else 0.0)
            if notes and rang == 0:
                diapositive.notes_slide.notes_text_frame.text = notes
        return premiere

    def _carte(self, diapositive, x, y, largeur, hauteur) -> None:
        """Fond d'une carte de chiffre clé, dans la forme du langage visuel (plat : bande à gauche)."""
        t = self.theme
        teinte = melange(t["fond"], t["accent"], 0.12)
        genre = self.lang["cartes"] if self.struct else "plat"
        if genre == "arrondi":
            carte = self.forme(diapositive, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, largeur, hauteur, teinte)
            carte.adjustments[0] = 0.12
        elif genre == "contour":
            self._contour(diapositive, x, y, largeur, hauteur, t["accent"], 1.75)
        elif genre == "haut":
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, x, y, largeur, hauteur, teinte)
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, x, y, largeur, 0.09, t["accent"])
        else:
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, x, y, largeur, hauteur, teinte)
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, x, y, 0.09, hauteur, t["accent"])

    def chiffres(self, titre: str, chiffres: list, notes: str):
        """Chiffres clés en grandes cartes. chiffres : [(valeur, libellé)]."""
        t = self.theme
        diapositive, haut = self.entete(titre)
        n = len(chiffres)
        par_ligne = min(n, PARAMETRES["chiffres_par_ligne_max"]) if n <= PARAMETRES["chiffres_par_ligne_max"] else math.ceil(n / 2)
        lignes = math.ceil(n / par_ligne)
        ecart = 0.3
        largeur = (self.zone - ecart * (par_ligne - 1)) / par_ligne
        libre = self.hauteur_libre(haut)
        hauteur = min(2.8, (libre - ecart * (lignes - 1)) / lignes)
        debut = haut + max(0.0, (libre - (lignes * hauteur + ecart * (lignes - 1))) / 2)
        for rang, (valeur, libelle) in enumerate(chiffres):
            x = self.marge + (rang % par_ligne) * (largeur + ecart)
            y = debut + (rang // par_ligne) * (hauteur + ecart)
            self._carte(diapositive, x, y, largeur, hauteur)
            interieur = largeur - 0.5
            taille_valeur = next((s for s in PARAMETRES["tailles_chiffre_pt"] if _lignes_necessaires(valeur, s, interieur, 0.6) <= 1),
                                 PARAMETRES["tailles_chiffre_pt"][-1])
            haut_valeur = hauteur * 0.55
            self.ligne(diapositive, valeur, x + 0.3, y + 0.1, interieur, haut_valeur, taille_valeur,
                       t["principale"], True, t["police_titre"])
            reste = hauteur - haut_valeur - 0.2
            taille_libelle = next((s for s in PARAMETRES["tailles_libelle_pt"]
                                   if _lignes_necessaires(libelle, s, interieur) * s * PARAMETRES["interligne"] / 72 <= reste),
                                  PARAMETRES["tailles_libelle_pt"][-1])
            self.ligne(diapositive, libelle, x + 0.3, y + 0.1 + haut_valeur, interieur, reste, taille_libelle)
        if notes:
            diapositive.notes_slide.notes_text_frame.text = notes
        return diapositive

    def citation(self, titre: str, texte: str, auteur: str, notes: str):
        """Une phrase mise en avant, en grand."""
        t = self.theme
        diapositive = self.nouvelle(t["fond"])
        if titre:
            self.titre(diapositive, titre, self.marge, 0.45, self.zone, 0.7, 20, t["accent"])
        elif diapositive.shapes.title is not None:
            element = diapositive.shapes.title._element
            element.getparent().remove(element)
        largeur = self.zone - 1.2
        haut_zone, bas_zone = 1.5, self.hauteur - (1.9 if auteur else 1.2)
        taille = next((s for s in PARAMETRES["tailles_citation_pt"]
                       if _lignes_necessaires(texte, s, largeur, 0.5) * s * PARAMETRES["interligne"] / 72 <= bas_zone - haut_zone),
                      PARAMETRES["tailles_citation_pt"][-1])
        hauteur_texte = _lignes_necessaires(texte, taille, largeur, 0.5) * taille * PARAMETRES["interligne"] / 72
        y = haut_zone + max(0.0, (bas_zone - haut_zone - hauteur_texte) / 2)
        self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.marge, y, 0.1, max(0.5, hauteur_texte), t["accent"])
        _, cadre = self.zone_texte(diapositive, self.marge + 0.5, y, largeur, hauteur_texte + 0.2)
        execution = cadre.paragraphs[0].add_run()
        execution.text = texte
        self.style(execution, taille, t["texte"], False, t["police_titre"])
        execution.font.italic = True
        if auteur:
            self.ligne(diapositive, "— " + auteur, self.marge + 0.5, y + hauteur_texte + 0.3, largeur, 0.5,
                       PARAMETRES["taille_auteur_citation_pt"], t["accent"], True)
        if notes:
            diapositive.notes_slide.notes_text_frame.text = notes
        return diapositive

    # --- Schémas : étapes en formes reliées par de vraies flèches ---------------

    def _etape(self, diapositive, rang: int, etape: dict, gauche, haut, largeur, hauteur, avertissements: list):
        """Une étape : rectangle arrondi avec son titre en gras et son texte. Renvoie la forme."""
        t = self.theme
        silhouette, remplissage = self.lang["etapes"] if self.struct else ("arrondi", "teinte")
        forme = self.forme(diapositive, MSO_SHAPE.RECTANGLE if silhouette == "droit" else MSO_SHAPE.ROUNDED_RECTANGLE,
                           gauche, haut, largeur, hauteur,
                           t["fond"] if remplissage == "contour" else melange(t["fond"], t["accent"], 0.12))
        forme.name = f"classinus_schema_etape_{rang}"
        forme.line.color.rgb = _couleur(t["accent"])
        forme.line.width = Pt(1.5)
        marge = PARAMETRES["schema_marge_texte_po"]
        interieur = largeur - 2 * marge
        cadre = forme.text_frame
        cadre.word_wrap = True
        cadre.auto_size = MSO_AUTO_SIZE.NONE
        cadre.vertical_anchor = MSO_ANCHOR.MIDDLE
        for cote in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
            setattr(cadre, cote, Inches(marge))
        taille = PARAMETRES["schema_tailles_pt"][-1]
        for candidate in PARAMETRES["schema_tailles_pt"]:
            lignes = (_lignes_necessaires(etape["titre"], candidate, interieur, 0.55) if etape["titre"] else 0) + \
                     (_lignes_necessaires(etape["texte"], candidate, interieur) if etape["texte"] else 0)
            if lignes * candidate * PARAMETRES["interligne"] / 72 <= hauteur - 2 * marge:
                taille = candidate
                break
        else:
            avertissements.append(f"Le schéma de « {etape['titre'] or etape['texte'][:30]} » a un texte trop long pour sa "
                                  "forme : raccourcis-le ou découpe le schéma en deux diapositives.")
        premier = True
        for texte, gras, couleur in ((etape["titre"], True, t["principale"]), (etape["texte"], False, t["texte"])):
            if not texte:
                continue
            paragraphe = cadre.paragraphs[0] if premier else cadre.add_paragraph()
            premier = False
            paragraphe.alignment = PP_ALIGN.CENTER
            execution = paragraphe.add_run()
            execution.text = texte
            self.style(execution, taille, couleur, gras, t["police_titre"] if gras else None)
        return forme

    @staticmethod
    def _sites(forme) -> list:
        """Les 4 points d'accroche d'un rectangle : haut, gauche, bas, droite (ordre de PowerPoint)."""
        x, y, l, h = forme.left, forme.top, forme.width, forme.height
        return [(x + l // 2, y), (x, y + h // 2), (x + l // 2, y + h), (x + l, y + h // 2)]

    def fleche(self, diapositive, depart, arrivee, coude: bool = False):
        """Vraie flèche (connecteur collé aux deux formes : elle suit si on les déplace).
        Un coude relie le bas de la dernière étape d'une rangée au haut de la première de la suivante."""
        if coude:
            meilleur = (2, 0)
        else:
            meilleur = min(
                ((i, j) for i in range(4) for j in range(4)),
                key=lambda ij: math.dist(self._sites(depart)[ij[0]], self._sites(arrivee)[ij[1]]),
            )
        x1, y1 = self._sites(depart)[meilleur[0]]
        x2, y2 = self._sites(arrivee)[meilleur[1]]
        genre = MSO_CONNECTOR.ELBOW if coude else MSO_CONNECTOR.STRAIGHT
        liaison = diapositive.shapes.add_connector(genre, x1, y1, x2, y2)
        liaison.begin_connect(depart, meilleur[0])
        liaison.end_connect(arrivee, meilleur[1])
        liaison.name = "classinus_schema_fleche"
        liaison.line.color.rgb = _couleur(self.theme["accent"])
        liaison.line.width = Pt(PARAMETRES["schema_epaisseur_fleche_pt"])
        trait = liaison.line._get_or_add_ln()
        trait.append(trait.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
        return liaison

    def schema(self, titre: str, genre: str, etapes: list, notes: str, avertissements: list):
        """Processus (étapes en ligne, sur deux rangées au besoin) ou cycle (étapes en cercle, la dernière
        renvoie à la première). etapes : [{"titre", "texte"}]. Renvoie la diapositive."""
        diapositive, haut = self.entete(titre)
        n = len(etapes)
        libre = self.hauteur_libre(haut)
        formes = []
        if genre == "cycle":
            largeur, hauteur = PARAMETRES["schema_cycle_largeur_po"], PARAMETRES["schema_cycle_hauteur_po"]
            while True:
                rx, ry = (self.zone - largeur) / 2, (libre - hauteur) / 2
                centres = [(self.largeur / 2 + rx * math.sin(2 * math.pi * k / n),
                            haut + libre / 2 - ry * math.cos(2 * math.pi * k / n)) for k in range(n)]
                gene = any(abs(a[0] - b[0]) < largeur + 0.2 and abs(a[1] - b[1]) < hauteur + 0.2
                           for i, a in enumerate(centres) for b in centres[i + 1:])
                if not gene or largeur < 1.6 or ry <= 0:
                    break
                largeur, hauteur = largeur * 0.92, hauteur * 0.92
            if gene:
                avertissements.append("Le cycle a trop d'étapes pour ne pas se chevaucher : réduis-les ou utilise un processus.")
            for k, (cx, cy) in enumerate(centres):
                formes.append(self._etape(diapositive, k + 1, etapes[k], cx - largeur / 2, cy - hauteur / 2,
                                          largeur, hauteur, avertissements))
            for k in range(n):
                self.fleche(diapositive, formes[k], formes[(k + 1) % n])
        else:
            maxi = PARAMETRES["schema_par_ligne_max"]
            par_ligne = n if n <= maxi else math.ceil(n / 2)
            lignes = math.ceil(n / par_ligne)
            ecart_x, ecart_y = PARAMETRES["schema_ecart_fleche_po"], PARAMETRES["schema_ecart_ligne_po"]
            largeur = (self.zone - ecart_x * (par_ligne - 1)) / par_ligne
            hauteur = min(PARAMETRES["schema_hauteur_max_po"], (libre - ecart_y * (lignes - 1)) / lignes)
            debut = haut + max(0.0, (libre - (lignes * hauteur + ecart_y * (lignes - 1))) / 2)
            for k in range(n):
                x = self.marge + (k % par_ligne) * (largeur + ecart_x)
                y = debut + (k // par_ligne) * (hauteur + ecart_y)
                formes.append(self._etape(diapositive, k + 1, etapes[k], x, y, largeur, hauteur, avertissements))
            for k in range(n - 1):
                self.fleche(diapositive, formes[k], formes[k + 1], coude=(k + 1) % par_ligne == 0)
        if notes:
            diapositive.notes_slide.notes_text_frame.text = notes
        return diapositive

    # --- Transitions et animations ----------------------------------------------

    @staticmethod
    def transition(diapositive, nom: str) -> None:
        """Transition d'entrée de la diapositive (fondu, poussée, balayage). Sans effet si le nom est inconnu."""
        balise, reglages = TRANSITIONS[nom]
        racine = diapositive._element
        for ancienne in racine.findall(qn("p:transition")):
            racine.remove(ancienne)
        transition = racine.makeelement(qn("p:transition"), {"spd": "med"})
        transition.append(transition.makeelement(qn(f"p:{balise}"), dict(reglages)))
        # Ordre du schéma PowerPoint : cSld, clrMapOvr, transition, timing.
        apres = racine.find(qn("p:clrMapOvr"))
        if apres is None:
            apres = racine.find(qn("p:cSld"))
        apres.addnext(transition)

    @staticmethod
    def _poser_timing(diapositive, clics: list, formes_texte: str) -> None:
        """Écrit l'animation de la diapositive : un clic par élément de `clics`, chacun étant une liste de cibles
        (XML <p:tgtEl>) qui apparaissent en fondu ensemble. `formes_texte` : les <p:bldP> des formes animées."""
        identifiant = [2]

        def suivant() -> int:
            identifiant[0] += 1
            return identifiant[0]

        duree = PARAMETRES["animation_duree_ms"]
        xml_clics = ""
        for cibles in clics:
            effets = ""
            for rang, cible in enumerate(cibles):
                genre = "clickEffect" if rang == 0 else "withEffect"
                effets += (
                    f'<p:par><p:cTn id="{suivant()}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="{genre}">'
                    f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                    f'<p:set><p:cBhvr><p:cTn id="{suivant()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                    f'{cible}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
                    f'<p:to><p:strVal val="visible"/></p:to></p:set>'
                    f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{suivant()}" dur="{duree}"/>{cible}</p:cBhvr></p:animEffect>'
                    f'</p:childTnLst></p:cTn></p:par>'
                )
            xml_clics += (
                f'<p:par><p:cTn id="{suivant()}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>'
                f'<p:par><p:cTn id="{suivant()}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                f'{effets}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>'
            )
        xml = (
            '<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par>'
            '<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
            f'{xml_clics}</p:childTnLst></p:cTn>'
            '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
            '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
            f'</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst><p:bldLst>{formes_texte}</p:bldLst></p:timing>'
        )
        racine = diapositive._element
        for ancien in racine.findall(qn("p:timing")):
            racine.remove(ancien)
        element = etree.fromstring(xml)
        suite = racine.find(qn("p:transition"))
        if suite is None:
            suite = racine.find(qn("p:clrMapOvr"))
        if suite is None:
            suite = racine.find(qn("p:cSld"))
        suite.addnext(element)

    @staticmethod
    def animer_puces(diapositive) -> bool:
        """Les puces apparaissent en fondu, une par une au clic (un clic par puce avec ses sous-puces).
        Renvoie False s'il n'y a rien à animer (moins de deux puces)."""
        etapes = []
        for forme in diapositive.shapes:
            if forme.name != _NOM_PUCES or not forme.has_text_frame:
                continue
            groupes = []
            for rang, paragraphe in enumerate(forme.text_frame.paragraphs):
                sous_puce = paragraphe._p.pPr is not None and paragraphe._p.pPr.get("marL") and \
                    int(paragraphe._p.pPr.get("marL")) > int(Inches(PARAMETRES["retrait_puce_po"])) and groupes
                if sous_puce:
                    groupes[-1][1] = rang
                else:
                    groupes.append([rang, rang])
            etapes += [(forme.shape_id, debut, fin) for debut, fin in groupes]
        if len(etapes) < 2:
            return False
        clics = [[f'<p:tgtEl><p:spTgt spid="{spid}"><p:txEl><p:pRg st="{debut}" end="{fin}"/></p:txEl></p:spTgt></p:tgtEl>']
                 for spid, debut, fin in etapes]
        formes = "".join(f'<p:bldP spid="{spid}" grpId="0" build="p"/>' for spid in sorted({e[0] for e in etapes}))
        _Dessin._poser_timing(diapositive, clics, formes)
        return True

    @staticmethod
    def animer_schema(diapositive) -> bool:
        """Les étapes du schéma apparaissent une par une au clic, chacune avec la flèche qui y mène. Dans un cycle,
        la flèche qui referme la boucle arrive avec la dernière étape. Renvoie False s'il n'y a pas de schéma
        avec au moins deux étapes."""
        etapes = [f for f in diapositive.shapes if f.name.startswith("classinus_schema_etape_")]
        fleches = [f for f in diapositive.shapes if f.name == "classinus_schema_fleche"]
        if len(etapes) < 2:
            return False

        def cible(forme) -> str:
            return f'<p:tgtEl><p:spTgt spid="{forme.shape_id}"/></p:tgtEl>'

        clics = []
        for rang, etape in enumerate(etapes):
            groupe = [cible(etape)]
            if rang >= 1 and rang - 1 < len(fleches):
                groupe.append(cible(fleches[rang - 1]))
            if rang == len(etapes) - 1:
                groupe += [cible(f) for f in fleches[len(etapes) - 1:]]
            clics.append(groupe)
        formes = "".join(f'<p:bldP spid="{e.shape_id}" grpId="0" animBg="1"/>' for e in etapes)
        _Dessin._poser_timing(diapositive, clics, formes)
        return True

    def sommaire(self, titre: str, entrees: list):
        par_page = PARAMETRES["entrees_par_sommaire"]
        pages = [entrees[i:i + par_page] for i in range(0, len(entrees), par_page)]
        for rang, page in enumerate(pages):
            suffixe = f" ({rang + 1}/{len(pages)})" if len(pages) > 1 else ""
            diapositive, haut = self.entete(titre + suffixe)
            pas = min(0.62, self.hauteur_libre(haut) / len(page))
            for n, entree in enumerate(page):
                y = haut + n * pas
                self.ligne(diapositive, f"{rang * par_page + n + 1:02d}", self.marge, y, 0.9, pas, 22,
                           self.theme["accent"], True, self.theme["police_titre"])
                self.ligne(diapositive, entree, self.marge + 0.9, y, self.zone - 0.9, pas,
                           20 if len(entree) < 80 else 16)

    def numeroter(self):
        total = len(self.p.slides)
        for numero, diapositive in enumerate(self.p.slides, start=1):
            for forme in list(diapositive.shapes):
                if forme.name == _NOM_NUMERO:
                    forme._element.getparent().remove(forme._element)
            if numero == 1 or diapositive._element.cSld.get("name") == _NOM_HORS_NUMERO:
                continue
            place = self.gabarit.get("numero")
            if place:
                boite, cadre = self.zone_texte(diapositive, *place)
            else:
                boite, cadre = self.zone_texte(diapositive, self.largeur - self.marge - PARAMETRES["numero_largeur_po"],
                                               self.hauteur - 0.62, PARAMETRES["numero_largeur_po"], 0.35)
            boite.name = _NOM_NUMERO
            paragraphe = cadre.paragraphs[0]
            paragraphe.alignment = PP_ALIGN.RIGHT
            execution = paragraphe.add_run()
            execution.text = f"{numero} / {total}"
            self.style(execution, PARAMETRES["taille_numero_pt"], self.theme["discret"])


# --- Point d'entrée --------------------------------------------------------

def _lire_transition(valeur, lieu: str, avertissements: list):
    """Nom de transition reconnu (clé de TRANSITIONS), "" pour aucune, None si rien n'est demandé."""
    nom = _mot_cle(valeur)
    if not nom:
        return None
    if nom in AUCUNE:
        return ""
    if nom in TRANSITIONS:
        return nom
    avertissements.append(f"Pour {lieu} : la transition « {nom} » est inconnue "
                          f"(choix : {', '.join(TRANSITIONS)} ou aucune), elle n'a pas été ajoutée.")
    return None


def _lire_animation(valeur, rang: int, avertissements: list) -> str:
    """Renvoie "puces", "etapes" (schéma) ou "" s'il n'y a pas d'animation à poser."""
    nom = _mot_cle(valeur)
    if not nom or nom in AUCUNE:
        return ""
    if nom in ("puces", "etapes"):
        return nom
    avertissements.append(f'Diapositive demandée {rang} : l\'animation « {nom} » est inconnue '
                          '(choix : "puces" ou "etapes"), elle n\'a pas été ajoutée.')
    return ""


def _normaliser_diapositives(diapositives) -> list:
    resultat = []
    for element in diapositives if isinstance(diapositives, (list, tuple)) else []:
        if isinstance(element, dict):
            resultat.append(element)
        elif _texte_propre(element):
            resultat.append({"contenu": _texte_propre(element)})
    return resultat


def _a_du_contenu(donnees: dict, flux: list, visuels: list) -> bool:
    return bool(flux or visuels or donnees.get("colonnes") or donnees.get("chiffres") or donnees.get("citation")
                or donnees.get("schema"))


def _decouper_en_groupes(liste: list, maximum: int) -> list:
    """Découpe en groupes de taille voisine, chacun d'au plus `maximum` éléments."""
    nombre = math.ceil(len(liste) / maximum)
    taille = math.ceil(len(liste) / nombre)
    return [liste[i:i + taille] for i in range(0, len(liste), taille)]


def _lire_schema(brut, rang: int, avertissements: list):
    """Lit {"type", "etapes"}. Renvoie (genre, étapes [{"titre", "texte"}]) ou None si inutilisable."""
    if not isinstance(brut, dict) or not isinstance(brut.get("etapes"), list):
        avertissements.append(f"Diapositive demandée {rang} : le schéma est incomplet "
                              '(attendu : {"type": "processus" ou "cycle", "etapes": [...]}), il n\'a pas été ajouté.')
        return None
    genre = _mot_cle(brut.get("type")) or "processus"
    if genre not in TYPES_SCHEMA:
        avertissements.append(f"Diapositive demandée {rang} : le type de schéma « {genre} » est inconnu "
                              f"(types : {', '.join(TYPES_SCHEMA)}), un processus a été dessiné.")
        genre = "processus"
    etapes = []
    for element in brut["etapes"]:
        if isinstance(element, dict):
            etape = {"titre": _texte_propre(element.get("titre")), "texte": _texte_propre(element.get("texte"))}
        else:
            texte = _texte_propre(element)
            court = len(texte) <= PARAMETRES["schema_titre_court_car"]
            etape = {"titre": texte if court else "", "texte": "" if court else texte}
        if etape["titre"] or etape["texte"]:
            etapes.append(etape)
    if len(etapes) < 2:
        avertissements.append(f"Diapositive demandée {rang} : un schéma demande au moins deux étapes, il n'a pas été ajouté.")
        return None
    return genre, etapes


def _blocs_speciaux(dessin, donnees: dict, titre: str, notes: str, style: dict, rang: int, avertissements: list):
    """Colonnes, chiffres clés, citation, schéma. Renvoie (notes déjà placées, visuels trouvés dans les colonnes)."""
    placees, visuels_colonnes = False, []

    def poser(diapositive):
        nonlocal placees
        if diapositive is not None and notes and not placees:
            diapositive.notes_slide.notes_text_frame.text = notes
            placees = True

    citation = donnees.get("citation")
    if isinstance(citation, str):
        citation = {"texte": citation}
    if isinstance(citation, dict) and _texte_propre(citation.get("texte")):
        poser(dessin.citation(titre, _texte_propre(citation["texte"]), _texte_propre(citation.get("auteur")), ""))
    elif citation:
        avertissements.append(f"Diapositive demandée {rang} : la citation est incomplète (texte requis), elle n'a pas été ajoutée.")

    chiffres = donnees.get("chiffres")
    if chiffres:
        valides = [(_texte_propre(c.get("valeur")), _texte_propre(c.get("libelle")))
                   for c in chiffres if isinstance(c, dict) and _texte_propre(c.get("valeur"))] if isinstance(chiffres, list) else []
        if len(valides) != len(chiffres):
            avertissements.append(f"Diapositive demandée {rang} : des chiffres clés sans valeur ont été ignorés "
                                  "(chaque élément : {\"valeur\": ..., \"libelle\": ...}).")
        for groupe in _decouper_en_groupes(valides, PARAMETRES["chiffres_max"]) if valides else []:
            poser(dessin.chiffres(titre, groupe, ""))

    schema = _lire_schema(donnees.get("schema"), rang, avertissements) if donnees.get("schema") else None
    if schema:
        genre, etapes = schema
        maxi = PARAMETRES["schema_etapes_max"]
        if genre == "cycle" and not PARAMETRES["schema_cycle_min"] <= len(etapes) <= maxi:
            avertissements.append(f"Diapositive demandée {rang} : un cycle va de {PARAMETRES['schema_cycle_min']} à {maxi} "
                                  "étapes, un processus a été dessiné à la place.")
            genre = "processus"
        groupes = _decouper_en_groupes(etapes, maxi)
        for numero, groupe in enumerate(groupes, start=1):
            suffixe = f" ({numero}/{len(groupes)})" if len(groupes) > 1 else ""
            poser(dessin.schema(f"{titre}{suffixe}".strip(), genre, groupe, "", avertissements))

    colonnes = donnees.get("colonnes")
    if colonnes:
        lues = []
        for colonne in colonnes if isinstance(colonnes, list) else []:
            brut = colonne if isinstance(colonne, dict) else {"contenu": colonne}
            flux, visuels = _lire_contenu(brut)
            visuels_colonnes += visuels
            if flux:
                lues.append({"titre": _texte_propre(brut.get("titre")), "flux": flux})
        if len(lues) >= 2:
            for groupe in _decouper_en_groupes(lues, PARAMETRES["colonnes_max"]):
                if len(groupe) == 1:
                    groupe = groupe + [{"titre": "", "flux": []}]
                largeur_max = (dessin.zone - PARAMETRES["ecart_colonnes_po"] * (len(groupe) - 1)) / len(groupe)
                for colonne in groupe:
                    colonne["flux"] = _preparer_formules(colonne["flux"], style["texte"], largeur_max, rang, avertissements)
                poser(dessin.colonnes(titre, groupe, ""))
        else:
            avertissements.append(f"Diapositive demandée {rang} : il faut au moins deux colonnes avec du texte, "
                                  "le contenu des colonnes a été ajouté en puces.")
            donnees["_colonnes_en_puces"] = [c["flux"] for c in lues]
    return placees, visuels_colonnes


def _preparer_visuels(visuels: list, fichiers: dict, rang: int, zone: float, avertissements: list) -> list:
    """Écarte les visuels inutilisables en le signalant."""
    prets = []
    for visuel in visuels:
        if visuel["genre"] == "image":
            for phrase in visuel.get("ignores", []):
                avertissements.append(f"Diapositive demandée {rang} : {phrase}")
            if fichiers.get(visuel["url"]):
                prets.append({**visuel, "fichier": fichiers[visuel["url"]]})
            else:
                avertissements.append(
                    f"Diapositive demandée {rang} : l'image {visuel['url'][:80]} n'a pas pu être téléchargée "
                    "(il faut une adresse publique et directe vers un fichier image, ou une image intégrée data:image/...;base64)."
                )
        elif visuel["genre"] == "graphique":
            prepare = _donnees_graphique(visuel["donnees"])
            if prepare:
                prets.append({**visuel, "prepare": prepare})
            else:
                avertissements.append(
                    f"Diapositive demandée {rang} : le graphique n'a pas pu être créé (type colonnes, barres, "
                    "ligne ou camembert, categories et series avec autant de valeurs numériques que de "
                    "catégories, une seule série pour un camembert)."
                )
        elif _pages_de_tableau(visuel["donnees"], zone, 4):
            prets.append(visuel)
        else:
            avertissements.append(
                f"Diapositive demandée {rang} : le tableau est incomplet (en_tetes et lignes sont requis), "
                "il n'a pas été ajouté."
            )
    return prets


def _eclater_phrase(element: dict, taille: int, couleur: str, largeur_max: float) -> list:
    """Une phrase avec une formule à fractions, sommes ou racines : texte, formule dessinée, texte.

    Si la formule ne peut pas être dessinée, elle reste dans la phrase, écrite en texte."""
    sorties, courant, puce = [], [], element["puce"]

    def vider():
        nonlocal courant, puce
        brut = _brut(courant).strip()
        if brut and not re.fullmatch(r"[.,;:]+", brut):
            courant = [{**courant[0], "t": courant[0]["t"].lstrip()}] + courant[1:]
            sorties.append(_paragraphe(courant, puce, element["retrait"]))
            puce = None
        courant = []

    for morceau in element["morceaux"]:
        dessinee = image_de_formule(morceau["latex"], taille, couleur) if morceau["latex"] else None
        if not dessinee:
            courant.append(morceau)
            continue
        vider()
        png, largeur, hauteur = dessinee
        reduction = min(1.0, largeur_max / largeur)
        sorties.append({"genre": "formule", "latex": morceau["latex"], "png": png, "taille": taille,
                        "largeur": largeur * reduction, "hauteur": hauteur * reduction})
    vider()
    return sorties


def _preparer_formules(flux: list, couleur: str, largeur_max: float, rang: int, avertissements: list) -> list:
    """Dessine les formules isolées ; celles qui ne peuvent pas l'être sont écrites en texte."""
    elements = []
    taille = PARAMETRES["tailles_corps_pt"][0]
    for element in flux:
        if element["genre"] == "paragraphe" and any(m["latex"] for m in element["morceaux"]):
            elements.extend(_eclater_phrase(element, taille, couleur, largeur_max))
            continue
        if element["genre"] != "formule":
            elements.append(element)
            continue
        dessinee = image_de_formule(element["latex"], taille, couleur)
        if dessinee:
            png, largeur, hauteur = dessinee
            reduction = min(1.0, largeur_max / largeur)
            elements.append({**element, "png": png, "taille": taille,
                             "largeur": largeur * reduction, "hauteur": hauteur * reduction})
        else:
            morceaux = [_morceau(t, niveau=n) for t, n in segments_en_ligne(element["latex"])]
            elements.append(_paragraphe(morceaux))
            avertissements.append(
                f"Diapositive demandée {rang} : la formule « {element['latex'][:80]} » a été écrite en texte "
                "simple (matrices et systèmes ne sont pas dessinés)."
            )
    return elements


def _appliquer_effets(presentation, premiere: int, generale: str, plages: list, avertissements: list) -> None:
    """Transitions (générale, puis celle de chaque diapositive demandée) et animations des puces.
    Seules les diapositives ajoutées par cet appel (à partir de `premiere`) sont touchées."""
    diapositives = list(presentation.slides)
    if generale:
        for diapositive in diapositives[premiere:]:
            _Dessin.transition(diapositive, generale)
    for debut, rang, donnees, fin in plages:
        propre = _lire_transition(donnees.get("transition"), f"la diapositive demandée {rang}", avertissements)
        for diapositive in diapositives[debut:fin]:
            if propre:
                _Dessin.transition(diapositive, propre)
            elif propre == "":
                for ancienne in diapositive._element.findall(qn("p:transition")):
                    diapositive._element.remove(ancienne)
        animation = _lire_animation(donnees.get("animation"), rang, avertissements)
        if animation == "puces":
            if not [_Dessin.animer_puces(d) for d in diapositives[debut:fin] if d is not None].count(True):
                avertissements.append(f"Diapositive demandée {rang} : l'animation des puces n'a pas été ajoutée, "
                                      "il faut au moins deux puces sur la diapositive.")
        elif animation == "etapes":
            # Toutes les parties d'un schéma coupé en plusieurs diapositives s'animent de la même façon.
            if not [_Dessin.animer_schema(d) for d in diapositives[debut:fin] if d is not None].count(True):
                avertissements.append(f"Diapositive demandée {rang} : l'animation des étapes n'a pas été ajoutée, "
                                      "il faut un schéma d'au moins deux étapes sur la diapositive.")


def construire_presentation(
    titre: str, diapositives, sous_titre: str = "", couleurs: dict = None,
    decor: str = "", police_titre: str = "", titre_sommaire: str = "", base: bytes = None,
    police_corps: str = "", modele: bytes = None, transition: str = "", langage: str = "",
):
    """
    Construit le .pptx, ou ajoute des diapositives à la suite de `base` (un .pptx existant).
    `transition` : effet d'entrée de toutes les diapositives ("fondu", "poussee", "balayage"), qu'une diapositive
    peut remplacer avec sa propre clé "transition". La suite d'une présentation garde celle du début.
    Renvoie (octets, avertissements) ; les avertissements sont des phrases pour l'IA.
    `modele` : un .pptx ou .potx de l'utilisateur dont on reprend le thème et les mises en page (ErreurModele s'il est illisible).
    """
    avertissements: list = []
    geo = {**PARAMETRES}
    if base:
        presentation = Presentation(io.BytesIO(base))
        mode = theme_pptx.detecter_mode(presentation)
        # Sans nouveau choix, la suite garde l'apparence du début.
        garde = theme_pptx.lire_reglages(presentation)
        couleurs = couleurs or garde.get("couleurs")
        decor = decor or garde.get("decor", "")
        police_titre = police_titre or garde.get("police", "")
        police_corps = police_corps or garde.get("corps", "")
        transition = transition or garde.get("transition", "")
        # Une présentation commencée avant les langages visuels garde l'apparence classique.
        langage = langages_pptx.nom_valide(langage) or garde.get("langage", "")
    elif modele:
        presentation = theme_pptx.ouvrir_modele(modele)
        mode = MODE_MODELE
    else:
        presentation = Presentation()
        presentation.slide_width = Inches(PARAMETRES["largeur_po"])
        presentation.slide_height = Inches(PARAMETRES["hauteur_po"])
        mode = MODE_CLASSINUS
    if mode == MODE_MODELE and not (couleurs or police_titre or police_corps or decor):
        # Le modèle fournit ses couleurs et ses polices ; un choix explicite de l'IA passerait avant.
        style = theme_pptx.style_du_modele(presentation, geo)
    else:
        if mode != MODE_CLASSINUS:
            langage = langages_pptx.CLASSIQUE
        elif not base:
            langage = langages_pptx.nom_valide(langage) or langages_pptx.choisir_automatiquement(_texte_propre(titre))
        style = _palette(couleurs, _texte_propre(titre), _texte_propre(decor).lower(), _texte_propre(police_titre),
                         _texte_propre(police_corps), langage)
    transition_generale = _lire_transition(transition, "la présentation", avertissements)
    reglages = {
        "couleurs": {"fond": style["fond"], "texte": style["texte"], "principale": style["series"][0],
                     "accent": style["accent"], "couverture": style["couverture_fond"]},
        "decor": style["decor"], "police": style["police_titre"], "corps": style["police"],
        "langage": style.get("langage", langages_pptx.CLASSIQUE), "transition": transition_generale,
    }
    if mode == MODE_CLASSINUS and not base:
        gabarit_nouveau = theme_pptx.gabarit_ancien(presentation, geo)
        theme_pptx.installer_theme(presentation, style, geo, _Dessin(presentation, style, gabarit_nouveau))
    gabarit = theme_pptx.gabarit_de(presentation, mode, geo)
    theme_pptx.memoriser_mode(presentation, mode, reglages)
    dessin = _Dessin(presentation, style, gabarit)

    demandes = _normaliser_diapositives(diapositives)
    if len(demandes) > PARAMETRES["diapositives_max"]:
        avertissements.append(
            f"Seules les {PARAMETRES['diapositives_max']} premières diapositives ont été ajoutées : "
            "ajoute les suivantes avec url_presentation."
        )
        demandes = demandes[: PARAMETRES["diapositives_max"]]
    lues = [(d, *_lire_contenu(d)) for d in demandes]

    # Images téléchargées ensemble, pour ne pas les attendre une par une.
    urls = sorted({v["url"] for _, _, visuels in lues for v in visuels if v["genre"] == "image"})
    with ThreadPoolExecutor(max_workers=6) as executeur:
        fichiers = dict(zip(urls, executeur.map(_telecharger_image, urls)))

    premiere_nouvelle = len(presentation.slides)
    if not base:
        presentation.core_properties.title = _texte_propre(titre)[:255]
        dessin.couverture(_texte_propre(titre), _texte_propre(sous_titre))
        if _texte_propre(titre_sommaire):
            titres = [(_texte_propre(d.get("titre")), _a_du_contenu(d, flux, visuels)) for d, flux, visuels in lues]
            sections = [t for t, rempli in titres if t and not rempli]
            entrees = sections if len(sections) >= 2 else [t for t, _ in titres if t]
            if entrees:
                dessin.sommaire(_texte_propre(titre_sommaire), entrees)

    plages, marque = [], None
    for rang, (donnees, flux, visuels) in enumerate(lues, start=1):
        if marque:
            plages.append((*marque, len(presentation.slides)))
        marque = (len(presentation.slides), rang, donnees)
        titre_diapo = _texte_propre(donnees.get("titre"))
        notes = _texte_propre(donnees.get("notes"))
        if titre_diapo and not _a_du_contenu(donnees, flux, visuels):
            diapositive = dessin.couverture(titre_diapo, section=True)
            if notes:
                diapositive.notes_slide.notes_text_frame.text = notes
            continue
        if any(donnees.get(cle) for cle in ("colonnes", "chiffres", "citation", "schema")):
            placees, en_plus = _blocs_speciaux(dessin, donnees, titre_diapo, notes, style, rang, avertissements)
            flux = flux + [e for reste in donnees.get("_colonnes_en_puces", []) for e in reste]
            visuels = visuels + en_plus
            if placees:
                notes = ""
            if not (flux or visuels):
                continue
        prets = _preparer_visuels(visuels, fichiers, rang, dessin.zone, avertissements)
        largeur_max = dessin.zone * (PARAMETRES["part_texte_avec_visuel"] if prets else 1)
        elements = _preparer_formules(flux, style["texte"], largeur_max, rang, avertissements)
        dessin.contenu(titre_diapo, elements, prets, notes)

    if marque:
        plages.append((*marque, len(presentation.slides)))
    _appliquer_effets(presentation, premiere_nouvelle, transition_generale or "", plages, avertissements)
    dessin.numeroter()
    sortie = io.BytesIO()
    presentation.save(sortie)
    for phrase in avertissements:
        logging.warning(phrase)
    return sortie.getvalue(), avertissements
