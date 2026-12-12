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
    image     : "https://..." ou {"url": "https://...", "legende": "..."}
    images    : liste d'images de la même forme
Une diapositive qui n'a qu'un titre devient une page de section.

Règle (12/12/2026) : rien ne doit être perdu. Ce qui ne tient pas sur une diapositive continue sur
la suivante, dont le titre porte la mention (2/3) ; ce qui ne peut pas être ajouté est signalé.

Les réglages visuels sont dans PARAMETRES : aucune valeur n'est écrite dans le code plus bas.
"""
import colorsys
import hashlib
import io
import json
import logging
import math
import re
from concurrent.futures import ThreadPoolExecutor

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from core.formules_pptx import image_de_formule, lignes_de_formule, segments_en_ligne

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
    "tailles_corps_pt": [28, 26, 24, 22, 20, 18],
    "taille_code_pt": 16,
    "police_code": "Consolas",
    "interligne": 1.2,
    "facteur_largeur_caractere": 0.45,
    "espace_apres_pt": 10,
    "retrait_puce_po": 0.32,
    "hauteur_barre_po": 0.08,
    "largeur_barre_po": 1.2,
    "tailles_tableau_pt": [16, 14, 12],
    "colonnes_max_par_tableau": 8,
    "taille_graphique_pt": 14,
    "part_texte_avec_visuel": 0.46,
    "ecart_po": 0.3,
    "diapositives_max": 300,
    "entrees_par_sommaire": 9,
    "image_octets_max": 12 * 1024 * 1024,
    "image_pixels_max": 2000,
    "image_delai_s": 15,
    "presentation_octets_max": 40 * 1024 * 1024,
}

# Aucune palette n'est imposée (12/12/2026) : l'IA choisit les couleurs selon le contenu.
DECORS = ("bande", "cercles", "filet")
POLICES_TITRE = ("Calibri", "Georgia", "Trebuchet MS", "Times New Roman", "Arial")
POLICE_CORPS = "Calibri"
# Si l'IA n'en donne aucune : une teinte tirée du titre, pour ne pas sortir toujours le même document.
SECOURS = {"fond": "FFFFFF", "texte": "1A1A1A", "saturation": 0.62, "luminosite": 0.34}
CONTRASTE_MIN = 4.5

_NOM_NUMERO = "classinus_numero"
_NOM_HORS_NUMERO = "classinus_hors_numero"

_RE_COULEUR = re.compile(r"^#?([0-9A-Fa-f]{6})$")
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


def _couleur_valide(valeur) -> str:
    trouve = _RE_COULEUR.match(str(valeur or "").strip())
    return trouve.group(1).upper() if trouve else ""


def _sur(fond: str) -> str:
    """Couleur de texte lisible sur un fond donné."""
    r, v, b = (int(fond[i:i + 2], 16) for i in (0, 2, 4))
    return "111111" if 0.299 * r + 0.587 * v + 0.114 * b > 150 else "FFFFFF"


def _texte_propre(valeur) -> str:
    return "" if valeur is None else str(valeur).strip()


def _luminance(couleur: str) -> float:
    composantes = []
    for i in (0, 2, 4):
        c = int(couleur[i:i + 2], 16) / 255
        composantes.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * composantes[0] + 0.7152 * composantes[1] + 0.0722 * composantes[2]


def _contraste(a: str, b: str) -> float:
    clair, sombre = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (clair + 0.05) / (sombre + 0.05)


def _melange(a: str, b: str, part: float) -> str:
    """`part` de la couleur b dans la couleur a."""
    return "".join(f"{round(int(a[i:i + 2], 16) * (1 - part) + int(b[i:i + 2], 16) * part):02X}" for i in (0, 2, 4))


def _lisible(couleur: str, fond: str) -> str:
    """Rapproche la couleur du noir ou du blanc jusqu'à ce qu'elle se lise sur le fond."""
    cible = max(("000000", "FFFFFF"), key=lambda c: _contraste(c, fond))
    for pas in range(11):
        essai = _melange(couleur, cible, pas / 10)
        if _contraste(essai, fond) >= CONTRASTE_MIN:
            return essai
    return cible


def _teinte_tournee(couleur: str, tour: float) -> str:
    teinte, luminosite, saturation = colorsys.rgb_to_hls(*(int(couleur[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    valeurs = colorsys.hls_to_rgb((teinte + tour) % 1, luminosite, saturation)
    return "".join(f"{round(v * 255):02X}" for v in valeurs)


def _palette(couleurs, titre: str, decor: str, police_titre: str) -> dict:
    """Construit la palette à partir des couleurs choisies par l'IA, en garantissant la lisibilité."""
    couleurs = couleurs if isinstance(couleurs, dict) else {}
    choix = {cle: _couleur_valide(couleurs.get(cle)) for cle in ("fond", "texte", "principale", "accent", "couverture")}
    fond = choix["fond"] or SECOURS["fond"]
    principale = choix["principale"]
    if not principale:
        teinte = int(hashlib.sha256(titre.encode()).hexdigest()[:4], 16) / 65535
        valeurs = colorsys.hls_to_rgb(teinte, SECOURS["luminosite"], SECOURS["saturation"])
        principale = "".join(f"{round(v * 255):02X}" for v in valeurs)
    accent = choix["accent"] or principale
    couverture = choix["couverture"] or principale
    decor = decor if decor in DECORS else DECORS[0]
    police = next((p for p in POLICES_TITRE if p.lower() == police_titre.lower()), POLICES_TITRE[0])
    texte = _lisible(choix["texte"] or SECOURS["texte"], fond)
    return {
        "fond": fond, "texte": texte, "principale": _lisible(principale, fond), "accent": accent,
        "discret": _lisible(_melange(texte, fond, 0.4), fond), "zebre": _melange(fond, accent, 0.09),
        "couverture_fond": couverture, "couverture_texte": _sur(couverture),
        "police_titre": police, "police": POLICE_CORPS, "decor": decor,
        "series": [principale, accent if accent != principale else _teinte_tournee(principale, 0.5),
                   _teinte_tournee(principale, 0.17), _teinte_tournee(principale, -0.17),
                   _melange(principale, texte, 0.5), _melange(principale, fond, 0.5)],
    }


# --- Lecture du contenu ----------------------------------------------------

def _morceau(texte: str, **style) -> dict:
    return {"t": texte, "g": False, "i": False, "code": False, "niveau": 0, "lien": "", **style}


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
        if formule:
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
            visuels.append({"genre": "image", "url": url, "legende": _texte_propre(donnees.get("legende"))})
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


def _telecharger_image(url: str):
    """Renvoie (octets, largeur, hauteur) d'une image lisible par PowerPoint, ou None."""
    try:
        from PIL import Image, ImageOps

        image = ImageOps.exif_transpose(Image.open(io.BytesIO(_telecharger(url, PARAMETRES["image_octets_max"]))))
        image.thumbnail((PARAMETRES["image_pixels_max"],) * 2)
        flux = io.BytesIO()
        if image.mode in ("RGBA", "LA", "P"):
            image.convert("RGBA").save(flux, "PNG")
        else:
            image.convert("RGB").save(flux, "JPEG", quality=88)
        return flux.getvalue(), image.width, image.height
    except Exception as e:
        logging.warning(f"Image non ajoutée à la présentation ({url[:120]}) : {e}")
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


def _paginer(flux: list, largeur_po: float, hauteur_po: float):
    """Renvoie (taille de police, pages). La plus grande taille qui tient sur une page, sinon plusieurs pages."""
    if not flux:
        return PARAMETRES["tailles_corps_pt"][-1], []
    for taille in PARAMETRES["tailles_corps_pt"]:
        if sum(_hauteur_element(e, taille, largeur_po) for e in flux) <= hauteur_po:
            return taille, [flux]
    taille = PARAMETRES["tailles_corps_pt"][-2]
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

class _Dessin:
    def __init__(self, presentation, theme: dict):
        self.p = presentation
        self.theme = theme
        self.largeur = presentation.slide_width / Inches(1)
        self.hauteur = presentation.slide_height / Inches(1)
        self.marge = PARAMETRES["marge_po"]
        self.zone = self.largeur - 2 * self.marge

    def style(self, execution, taille, couleur=None, gras=False, police=None):
        execution.font.name = police or self.theme["police"]
        execution.font.size = Pt(taille)
        execution.font.bold = gras
        execution.font.color.rgb = _couleur(couleur or self.theme["texte"])

    def forme(self, diapositive, genre, gauche, haut, largeur, hauteur, couleur):
        forme = diapositive.shapes.add_shape(genre, Inches(gauche), Inches(haut), Inches(largeur), Inches(hauteur))
        forme.fill.solid()
        forme.fill.fore_color.rgb = _couleur(couleur)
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
              gras=False, police=None, alignement=None):
        _, cadre = self.zone_texte(diapositive, gauche, haut, largeur, hauteur)
        paragraphe = cadre.paragraphs[0]
        if alignement is not None:
            paragraphe.alignment = alignement
        execution = paragraphe.add_run()
        execution.text = texte
        self.style(execution, taille, couleur, gras, police)

    def nouvelle(self, fond: str, numerotee: bool = True):
        """Diapositive avec un vrai titre PowerPoint (plan, accessibilité)."""
        dispositions = self.p.slide_layouts
        disposition = next((d for d in dispositions if d.name == "Title Only"), dispositions[len(dispositions) - 1])
        diapositive = self.p.slides.add_slide(disposition)
        for emplacement in list(diapositive.placeholders):
            if emplacement.placeholder_format.type not in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE):
                emplacement._element.getparent().remove(emplacement._element)
        remplissage = diapositive.background.fill
        remplissage.solid()
        remplissage.fore_color.rgb = _couleur(fond)
        if not numerotee:
            diapositive._element.cSld.set("name", _NOM_HORS_NUMERO)
        return diapositive

    def titre(self, diapositive, texte, gauche, haut, largeur, hauteur, taille, couleur, ancrage=MSO_ANCHOR.MIDDLE):
        forme = diapositive.shapes.title
        if forme is None:
            forme, _ = self.zone_texte(diapositive, gauche, haut, largeur, hauteur)
        forme.left, forme.top, forme.width, forme.height = Inches(gauche), Inches(haut), Inches(largeur), Inches(hauteur)
        cadre = forme.text_frame
        cadre.word_wrap = True
        cadre.auto_size = MSO_AUTO_SIZE.NONE
        cadre.vertical_anchor = ancrage
        cadre.text = ""
        paragraphe = cadre.paragraphs[0]
        paragraphe.alignment = PP_ALIGN.LEFT
        paragraphe.line_spacing = 1.0
        execution = paragraphe.add_run()
        execution.text = texte
        self.style(execution, taille, couleur, True, self.theme["police_titre"])

    def decor(self, diapositive):
        t = self.theme
        if t["decor"] == "cercles":
            clair = _melange(t["couverture_fond"], t["couverture_texte"], 0.16)
            self.forme(diapositive, MSO_SHAPE.OVAL, self.largeur - 3.6, -1.4, 5.0, 5.0, clair)
            self.forme(diapositive, MSO_SHAPE.OVAL, self.largeur - 2.0, self.hauteur - 2.2, 1.4, 1.4, clair)
        elif t["decor"] == "bande":
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, 0, 0.28, self.hauteur, t["accent"])
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, 0, self.hauteur - 0.28, self.largeur, 0.28, t["accent"])
        else:
            self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.marge + 0.4, 1.3, 1.6, 0.1, t["accent"])

    def couverture(self, titre: str, sous_titre: str = ""):
        """Page d'ouverture ou de section."""
        t = self.theme
        diapositive = self.nouvelle(t["couverture_fond"], numerotee=False)
        self.decor(diapositive)
        gauche, largeur = self.marge + 0.3, self.largeur * 0.68
        tailles = PARAMETRES["taille_titre_couverture_pt"]
        taille = next((s for s in tailles if _lignes_necessaires(titre, s, largeur, 0.55) <= 3), tailles[-1])
        self.titre(diapositive, titre, gauche, 1.7, largeur, 2.6, taille, t["couverture_texte"], MSO_ANCHOR.BOTTOM)
        if sous_titre:
            self.ligne(diapositive, sous_titre, gauche, 4.55, largeur, 1.6,
                       PARAMETRES["taille_sous_titre_pt"], t["couverture_texte"])
        return diapositive

    def geometrie_titre(self, titre: str) -> tuple:
        """(taille, hauteur du titre, haut de la zone libre), pour qu'un titre long ne touche rien."""
        tailles = PARAMETRES["tailles_titre_pt"]
        taille = next((s for s in tailles if _lignes_necessaires(titre, s, self.zone, 0.55) <= 1), None)
        if taille is None:
            taille = next((s for s in tailles[1:] if _lignes_necessaires(titre, s, self.zone, 0.55) <= 2), tailles[-1])
        lignes = _lignes_necessaires(titre, taille, self.zone, 0.55)
        hauteur = max(PARAMETRES["hauteur_titre_po"], lignes * taille * PARAMETRES["interligne"] / 72 + 0.2)
        return taille, hauteur, PARAMETRES["haut_titre_po"] + hauteur + PARAMETRES["hauteur_barre_po"] + 0.3

    def entete(self, titre: str):
        """Nouvelle diapositive de contenu. Renvoie (diapositive, haut de la zone libre)."""
        t = self.theme
        diapositive = self.nouvelle(t["fond"])
        taille, hauteur, libre = self.geometrie_titre(titre)
        haut = PARAMETRES["haut_titre_po"]
        if titre:
            self.titre(diapositive, titre, self.marge, haut, self.zone, hauteur, taille, t["principale"])
        elif diapositive.shapes.title is not None:
            element = diapositive.shapes.title._element
            element.getparent().remove(element)
        self.forme(diapositive, MSO_SHAPE.RECTANGLE, self.marge + 0.1, haut + hauteur + 0.04,
                   PARAMETRES["largeur_barre_po"], PARAMETRES["hauteur_barre_po"], t["accent"])
        return diapositive, libre

    def hauteur_libre(self, haut: float) -> float:
        return self.hauteur - haut - 0.7

    def flux(self, diapositive, elements: list, gauche: float, haut: float, largeur: float, taille: int):
        """Écrit les paragraphes et les formules les uns sous les autres, dans l'ordre."""
        groupe: list = []
        y, numero = haut, 0

        def vider():
            nonlocal y, groupe, numero
            if not groupe:
                return
            hauteur = sum(_hauteur_element(e, taille, largeur) for e in groupe)
            _, cadre = self.zone_texte(diapositive, gauche, y, largeur, hauteur)
            for rang, element in enumerate(groupe):
                paragraphe = cadre.paragraphs[0] if rang == 0 else cadre.add_paragraph()
                paragraphe.line_spacing = 1.0
                paragraphe.space_after = Pt(0 if element["code"] else PARAMETRES["espace_apres_pt"])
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
            y += h + PARAMETRES["espace_apres_pt"] / 72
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
            symbole = "–" if element["retrait"] else "•"
            proprietes.append(proprietes.makeelement(qn("a:buChar"), {"char": symbole}))

    def tableau(self, diapositive, page: dict, gauche: float, haut: float):
        t = self.theme
        lignes, largeurs = page["lignes"], page["largeurs"]
        hauteurs = [_hauteur_ligne(l, largeurs, page["taille"]) for l in lignes]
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
                execution = cellule.text_frame.paragraphs[0].add_run()
                execution.text = texte
                self.style(execution, page["taille"], _sur(fond) if entete else t["texte"], entete)
                cellule.fill.solid()
                cellule.fill.fore_color.rgb = _couleur(fond)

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
        image._element.nvPicPr.cNvPr.set("descr", legende or visuel["url"])
        if legende:
            self.ligne(diapositive, legende, gauche, haut + h + 0.05, largeur, 0.4, 13,
                       self.theme["discret"], alignement=PP_ALIGN.CENTER)

    def visuel(self, diapositive, visuel: dict, gauche, haut, largeur, hauteur):
        if visuel["genre"] == "tableau":
            self.tableau(diapositive, visuel["page"], gauche, haut)
        elif visuel["genre"] == "graphique":
            self.graphique(diapositive, visuel["prepare"], visuel["donnees"], gauche, haut, largeur, hauteur)
        else:
            self.image(diapositive, visuel, gauche, haut, largeur, hauteur)

    def contenu(self, titre: str, flux: list, visuels: list, notes: str):
        """Répartit une diapositive demandée sur autant de pages que nécessaire."""
        hauteur = self.hauteur_libre(self.geometrie_titre(f"{titre} (10/10)".strip())[2])
        plan = []  # (texte de la page, taille, visuel, largeur du texte, largeur du visuel)

        # Peu de texte : le premier visuel se place à côté, les suivants ont leur propre page.
        if flux and visuels:
            largeur_texte = self.zone * PARAMETRES["part_texte_avec_visuel"]
            largeur_visuel = self.zone - largeur_texte - PARAMETRES["ecart_po"]
            taille, pages = _paginer(flux, largeur_texte, hauteur)
            prets = [visuels[0]]
            if visuels[0]["genre"] == "tableau":
                decoupe = _pages_de_tableau(visuels[0]["donnees"], largeur_visuel, hauteur)
                tient = len(decoupe) == 1 and len(decoupe[0]["largeurs"]) <= 4
                prets = [{**visuels[0], "page": decoupe[0]}] if tient else []
            if len(pages) == 1 and prets:
                plan.append((flux, taille, prets[0], largeur_texte, largeur_visuel))

        restants = visuels[1:] if plan else visuels
        if not plan:
            taille, pages = _paginer(flux, self.zone, hauteur)
            plan += [(page, taille, None, self.zone, 0) for page in pages]
        if restants:
            for visuel in restants:
                if visuel["genre"] == "tableau":
                    plan += [([], taille, {**visuel, "page": p}, 0, self.zone)
                             for p in _pages_de_tableau(visuel["donnees"], self.zone, hauteur)]
                else:
                    plan.append(([], taille, visuel, 0, self.zone))
        # Toutes les images demandées ont échoué : le titre et les notes restent.
        plan = plan or [([], 0, None, self.zone, 0)]

        for rang, (page, taille, visuel, largeur_texte, largeur_visuel) in enumerate(plan):
            suffixe = f" ({rang + 1}/{len(plan)})" if len(plan) > 1 else ""
            diapositive, haut = self.entete(f"{titre}{suffixe}".strip())
            if page:
                self.flux(diapositive, page, self.marge, haut, largeur_texte, taille)
            if visuel:
                gauche = self.marge + (largeur_texte + PARAMETRES["ecart_po"] if page else 0)
                self.visuel(diapositive, visuel, gauche, haut, largeur_visuel, self.hauteur_libre(haut))
            if notes and rang == 0:
                diapositive.notes_slide.notes_text_frame.text = notes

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
            boite, cadre = self.zone_texte(diapositive, self.largeur - self.marge - 1.5, self.hauteur - 0.62, 1.5, 0.35)
            boite.name = _NOM_NUMERO
            paragraphe = cadre.paragraphs[0]
            paragraphe.alignment = PP_ALIGN.RIGHT
            execution = paragraphe.add_run()
            execution.text = f"{numero} / {total}"
            self.style(execution, PARAMETRES["taille_numero_pt"], self.theme["discret"])


# --- Point d'entrée --------------------------------------------------------

def _normaliser_diapositives(diapositives) -> list:
    resultat = []
    for element in diapositives if isinstance(diapositives, (list, tuple)) else []:
        if isinstance(element, dict):
            resultat.append(element)
        elif _texte_propre(element):
            resultat.append({"contenu": _texte_propre(element)})
    return resultat


def _preparer_visuels(visuels: list, fichiers: dict, rang: int, zone: float, avertissements: list) -> list:
    """Écarte les visuels inutilisables en le signalant."""
    prets = []
    for visuel in visuels:
        if visuel["genre"] == "image":
            if fichiers.get(visuel["url"]):
                prets.append({**visuel, "fichier": fichiers[visuel["url"]]})
            else:
                avertissements.append(
                    f"Diapositive demandée {rang} : l'image {visuel['url']} n'a pas pu être téléchargée "
                    "(il faut une adresse publique et directe vers un fichier image)."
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


def _preparer_formules(flux: list, couleur: str, largeur_max: float, rang: int, avertissements: list) -> list:
    """Dessine les formules isolées ; celles qui ne peuvent pas l'être sont écrites en texte."""
    elements = []
    taille = PARAMETRES["tailles_corps_pt"][0]
    for element in flux:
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


def construire_presentation(
    titre: str, diapositives, sous_titre: str = "", couleurs: dict = None,
    decor: str = "", police_titre: str = "", titre_sommaire: str = "", base: bytes = None,
):
    """
    Construit le .pptx, ou ajoute des diapositives à la suite de `base` (un .pptx existant).
    Renvoie (octets, avertissements) ; les avertissements sont des phrases pour l'IA.
    """
    avertissements: list = []
    if base:
        presentation = Presentation(io.BytesIO(base))
        # Sans nouveau choix, la suite garde l'apparence du début.
        try:
            garde = json.loads(presentation.core_properties.category or "{}")
        except ValueError:
            garde = {}
        couleurs = couleurs or garde.get("couleurs")
        decor = decor or garde.get("decor", "")
        police_titre = police_titre or garde.get("police", "")
    else:
        presentation = Presentation()
        presentation.slide_width = Inches(PARAMETRES["largeur_po"])
        presentation.slide_height = Inches(PARAMETRES["hauteur_po"])
    style = _palette(couleurs, _texte_propre(titre), _texte_propre(decor).lower(), _texte_propre(police_titre))
    presentation.core_properties.category = json.dumps({
        "couleurs": {"fond": style["fond"], "texte": style["texte"], "principale": style["series"][0],
                     "accent": style["accent"], "couverture": style["couverture_fond"]},
        "decor": style["decor"], "police": style["police_titre"],
    }, separators=(",", ":"))
    dessin = _Dessin(presentation, style)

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

    if not base:
        presentation.core_properties.title = _texte_propre(titre)[:255]
        dessin.couverture(_texte_propre(titre), _texte_propre(sous_titre))
        if _texte_propre(titre_sommaire):
            titres = [(_texte_propre(d.get("titre")), bool(flux or visuels)) for d, flux, visuels in lues]
            sections = [t for t, rempli in titres if t and not rempli]
            entrees = sections if len(sections) >= 2 else [t for t, _ in titres if t]
            if entrees:
                dessin.sommaire(_texte_propre(titre_sommaire), entrees)

    for rang, (donnees, flux, visuels) in enumerate(lues, start=1):
        titre_diapo = _texte_propre(donnees.get("titre"))
        notes = _texte_propre(donnees.get("notes"))
        if titre_diapo and not (flux or visuels):
            diapositive = dessin.couverture(titre_diapo)
            if notes:
                diapositive.notes_slide.notes_text_frame.text = notes
            continue
        prets = _preparer_visuels(visuels, fichiers, rang, dessin.zone, avertissements)
        largeur_max = dessin.zone * (PARAMETRES["part_texte_avec_visuel"] if prets else 1)
        elements = _preparer_formules(flux, style["texte"], largeur_max, rang, avertissements)
        dessin.contenu(titre_diapo, elements, prets, notes)

    dessin.numeroter()
    sortie = io.BytesIO()
    presentation.save(sortie)
    for phrase in avertissements:
        logging.warning(phrase)
    return sortie.getvalue(), avertissements
