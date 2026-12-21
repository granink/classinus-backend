"""Construction d'un document Word (.docx) à partir d'un texte markdown simple.

Mise en forme prise en charge : titres (# à ####), gras, italique, code en ligne, liens,
listes à puces et numérotées (avec sous-niveaux, chaque liste numérotée repart de 1),
tableaux, citations (>), blocs de code (```), séparateurs (---), page A4, numéros de page.

Ajouts du 12/12/2026 : couleurs et polices choisies selon le contenu, page de garde, sommaire cliquable, formules
LaTeX ($...$ et $$...$$) converties en vraies équations Word, images (![légende](https://...)), sauts de
page, alignements (:::centre), souligné (<u>) et barré (~~), et suite d'un document déjà généré
(paramètre document_existant), pour dépasser la longueur d'un seul appel du modèle.

Ajouts du 20/12/2026 : vraies notes de bas de page Word ([^1] dans le texte, [^1]: texte sur sa ligne, voir
core/notes_bas_de_page_word.py) et filigrane texte (paramètre `filigrane`, voir core/filigrane_word.py).

Tous les réglages visuels sont dans PARAMETRES : aucune valeur n'est écrite dans le code plus bas.
"""
import copy
import io
import logging
import re
import time
from contextvars import ContextVar

import docx as docx_lib
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import (
    WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX, WD_TAB_ALIGNMENT, WD_TAB_LEADER,
)
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

from core import langages_documents
from core.couleurs_documents import couleur_de_secours, couleur_valide, lisible, melange
from core.filigrane_word import ajouter_filigrane, texte_valide as filigrane_valide
from core.normalisation_document import MARQUEUR_NOTE_DEBUT, MARQUEUR_NOTE_FIN, extraire_notes, normaliser_markdown
from core.notes_bas_de_page_word import NotesBasDePage, taille_note
from core.textes_documents import langues_disponibles, texte_document

PARAMETRES = {
    "largeur_page_mm": 210,
    "hauteur_page_mm": 297,
    "marge_cm": 2.5,
    "police": "Calibri",
    "taille_police_pt": 11,
    "espace_apres_pt": 6,
    "police_code": "Consolas",
    "taille_code_pt": 10,
    "retrait_code_cm": 0.5,
    "couleur_entete_tableau": "D9E2F3",
    "couleur_lien": "0563C1",
    "couleur_separateur": "A6A6A6",
    "espace_cellule_pt": 2,
    "espace_apres_tableau_pt": 8,
    # Allure des tableaux : traits fins teintés, sans bordures verticales, une ligne sur deux légèrement colorée
    "tableau_trait_fort": 12,  # épaisseur en huitièmes de point (haut, bas)
    "tableau_trait_fin": 4,  # entre les lignes
    "tableau_marge_cellule_twips": {"top": 70, "left": 120, "bottom": 70, "right": 120},
    "tableau_part_blanc_trait": 0.6,  # part de blanc mélangée à la couleur d'accent
    "tableau_part_blanc_bande": 0.95,
    # Mise en page
    "interligne": 1.15,
    "titres_espace_avant_pt": [20, 14, 10, 8],
    "titres_espace_apres_pt": [8, 5, 4, 3],
    "titre1_trait": 6,
    "citation_trait": 24,
    "citation_retrait_cm": 0.6,
    "fond_code": "F4F4F5",
    "code_trait": 18,
    "puce": "\u2022",
    # Accents mathématiques : accent produit par la conversion, et signe combinant qui le remplace
    "accents_formules": {
        "^": "\u0302", "~": "\u0303", "\u02d9": "\u0307", "\u00a8": "\u0308", "\u2192": "\u20d7",
        "\u02c7": "\u030c", "\u00b4": "\u0301", "`": "\u0300", "\u02d8": "\u0306",
    },
    "operateurs_limites": ["lim", "max", "min", "sup", "inf"],
    "barres_formules": ["\u2015", "\u00af", "\u203e", "_", "\u0332"],
    "niveau_titre_max": 4,
    "niveau_liste_max": 3,
    # Aucun thème n'est imposé (12/12/2026) : l'IA choisit couleurs et polices selon le contenu.
    "polices": ["Calibri", "Arial", "Georgia", "Times New Roman", "Trebuchet MS", "Cambria", "Garamond"],
    "texte_defaut": "1A1A1A",
    "taille_titre_document_pt": 28,
    "tailles_titres_pt": [18, 14, 12, 11],
    "langue_defaut": "fr",
    "codes_langue_word": {"fr": "fr-FR", "en": "en-US"},  # langue déclarée dans le fichier (correcteur de Word)
    "sommaire_tabulation_cm": 16.0,  # position du numéro de page (largeur utile : 21 cm moins 2 marges de 2,5 cm)
    # Repli de sécurité seulement : les textes visibles (Sommaire, image indisponible) viennent de la table
    # Supabase textes_documents (core/textes_documents.py). Ces valeurs ne servent que si la base est injoignable.
    "libelles": {
        "fr": {
            "sommaire": "Sommaire",
            "image_indisponible": "[Image non disponible : {alt}]",
        },
        "en": {
            "sommaire": "Table of contents",
            "image_indisponible": "[Image unavailable: {alt}]",
        },
    },
    # Page de garde et sommaire
    "garde_espace_avant_cm": 6,
    "garde_taille_sous_titre_pt": 16,
    "garde_taille_auteur_pt": 12,
    "garde_espace_entre_pt": 24,
    "sommaire_niveau_max": 3,
    "sommaire_retrait_cm": 0.6,
    "sommaire_titre_pt": 18,
    "sommaire_espace_pt": 3,
    "signet_prefixe": "_Toc",
    "signet_sommaire": "_classinus_sommaire",
    # Images : seules les adresses publiques sont téléchargées (protection SSRF dans core/securite_url.py)
    "image_hauteur_max_cm": 18,
    "image_octets_max": 8_000_000,
    "image_pixels_max": 1800,
    "image_pixels_total_max": 40_000_000,
    "image_delai_s": 10,
    "images_max": 20,
    "images_budget_s": 60,
    "image_agent": "Classinus/1.0 (generation Word)",
    "legende_taille_pt": 9,
    # Numéro d'équation à droite (\tag{...}) et en-tête courant (19/12/2026)
    "equation_numero_largeur_cm": 1.4,
    "en_tete_taille_pt": 9,
    "en_tete_part_blanc": 0.35,  # couleur du texte de l'en-tête : la couleur du texte mélangée à du blanc
    "en_tete_trait": 4,
    "en_tete_texte_max": 120,
    "exigences_max": 12,
    "exigence_longueur_max": 80,
    # Formules : au delà de cette longueur, le texte LaTeX est gardé tel quel
    "formule_longueur_max": 2000,
    "formule_lignes_max": 40,
    # Marque gardée dans les propriétés du fichier pour reprendre le même thème à la suite d'un document
    "marque_options": "classinus-word:",
    # Mise en page choisie par l'IA (13/12/2026) : orientation, marges, taille du texte, interligne
    "marge_min_cm": 1.0,
    "marge_max_cm": 4.0,
    "taille_min_pt": 8,
    "taille_max_pt": 16,
    "interligne_min": 1.0,
    "interligne_max": 2.5,
    # Encadrés (fond coloré avec barre à gauche) : nom -> (fond, barre). None : dérivé de la couleur d'accent.
    "encadres": {
        "encadre": None, "definition": None, "exemple": None, "theoreme": None,
        "info": ("E8F1FB", "2F6FB3"), "astuce": ("E9F6EC", "2E8B4F"), "succes": ("E9F6EC", "2E8B4F"),
        "attention": ("FFF4DC", "D98E04"), "danger": ("FDEAEA", "C0392B"),
    },
    "noms_encadres": {
        "encadre": "encadre", "encadré": "encadre", "boite": "encadre", "boîte": "encadre", "fond": "encadre",
        "box": "encadre", "callout": "encadre", "note": "info", "info": "info", "astuce": "astuce", "tip": "astuce",
        "succes": "succes", "succès": "succes", "success": "succes", "attention": "attention",
        "warning": "attention", "danger": "danger", "definition": "definition", "définition": "definition",
        "exemple": "exemple", "example": "exemple", "theoreme": "theoreme", "théorème": "theoreme",
        "theorem": "theoreme",
    },
    "noms_bandeau": ["bandeau", "banner"],
    "noms_colonnes": ["colonnes", "colonne", "columns", "column"],
    "encadre_part_blanc_fond": 0.9,
    "encadre_part_blanc_fond_perso": 0.88,
    "encadre_trait": 24,
    "encadre_retrait_cm": 0.3,
    "encadre_espace_cm": 0.25,
    "colonnes_max": 3,
    "colonnes_espace_cm": 1.0,
    # Notes de bas de page (20/12/2026) : taille du texte des notes = part de la taille du texte, avec un minimum
    "note_part_taille": 0.8,
    "note_taille_min_pt": 8,
    # Filigrane texte (20/12/2026) : dans l'en-tête, en diagonale, derrière le texte, comme Insertion > Filigrane
    "filigrane": {
        "longueur_max": 40,
        "couleur": "C0C0C0",
        "opacite": ".5",
        "rotation": 315,
        "hauteur_max_pt": 120,
        "largeur_par_caractere": 0.55,  # largeur d'une lettre par rapport à la hauteur du mot
        "part_page_utilisee": 0.85,  # part du petit côté de la page que le mot en diagonale peut occuper
    },
}

_RENDU: ContextVar = ContextVar("rendu_word", default=None)

_STYLE_PUCE = {0: "List Bullet", 1: "List Bullet 2", 2: "List Bullet 3"}
_STYLE_NUMERO = {0: "List Number", 1: "List Number 2", 2: "List Number 3"}

_RE_TITRE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_RE_PUCE = re.compile(r"^(\s*)[-*\u2022+]\s+(.*\S)\s*$")
_RE_NUMERO = re.compile(r"^(\s*)\d+[.)]\s+(.*\S)\s*$")
_RE_SEPARATEUR = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
_RE_LIGNE_TABLEAU = re.compile(r"^\s*\|.*\|\s*$")
_RE_SEPARATEUR_TABLEAU = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
_RE_CITATION = re.compile(r"^\s*>\s?(.*)$")
_RE_CODE = re.compile(r"^\s*```")
_RE_NOMBRE = re.compile(r"^[\s+\-]?[\d\s.,%\u20ac$]+$")

_RE_EN_LIGNE = re.compile(
    r"\*\*\*(?P<gi>.+?)\*\*\*"
    r"|\*\*(?P<g>.+?)\*\*"
    r"|__(?P<g2>.+?)__"
    r"|(?<![\w*])\*(?!\s)(?P<i>[^*]+?)(?<!\s)\*(?![\w*])"
    r"|(?<![\w_])_(?!\s)(?P<i2>[^_]+?)(?<!\s)_(?![\w_])"
    r"|`(?P<c>[^`]+)`"
    r"|\[(?P<lt>[^\]]+)\]\((?P<lu>https?://[^)\s]+)\)"
    r"|<u>(?P<u>.+?)</u>"
    r"|~~(?P<s>.+?)~~"
    r"|(?P<br><br\s*/?>)"
    r"|<sub>(?P<sub>.+?)</sub>"
    r"|<sup>(?P<sup>.+?)</sup>"
    r"|==(?=\S)(?P<mark>[^=\n]+?)(?<=\S)=="
    r"|\$\$(?P<d>.+?)\$\$"
    r"|\\\((?P<m2>.+?)\\\)"
    r"|(?<![\\\w$])\$(?!\s|\$)(?P<m>[^$\n]+?)(?<![\s\\])\$(?![\w$])"
    + "|" + re.escape(MARQUEUR_NOTE_DEBUT) + r"(?P<note>\d+)" + re.escape(MARQUEUR_NOTE_FIN)
)
_RE_SAUT_PAGE = re.compile(
    r"^\s*(\\newpage|\\pagebreak|<pagebreak\s*/?>|<!--\s*(page-?break|saut[ -]de[ -]page)\s*-->"
    r"|\[(saut de page|page break)\])\s*$",
    re.IGNORECASE,
)
_RE_ALIGNEMENT = re.compile(r"^\s*:::\s*(centre|center|droite|right|gauche|left|justifi[ée]|justify)\s*$", re.IGNORECASE)
_RE_FIN_ALIGNEMENT = re.compile(r"^\s*:::\s*$")
_RE_DIRECTIVE = re.compile(r"^\s*:::\s*(?P<nom>[^\s:]+)(?:\s+(?P<argument>\S.*?))?\s*$")
_RE_SEPARATEUR_COLONNE = re.compile(r"^\s*(\|\|\||:::\s*(colonne|column|suivante|next))\s*$", re.IGNORECASE)
_RE_IMAGE = re.compile(r'^\s*!\[(?P<alt>[^\]]*)\]\((?P<url>https?://[^)\s]+)(?:\s+"[^"]*")?\)\s*$')
_ALIGNEMENTS = {
    "centre": WD_ALIGN_PARAGRAPH.CENTER, "center": WD_ALIGN_PARAGRAPH.CENTER,
    "droite": WD_ALIGN_PARAGRAPH.RIGHT, "right": WD_ALIGN_PARAGRAPH.RIGHT,
    "gauche": WD_ALIGN_PARAGRAPH.LEFT, "left": WD_ALIGN_PARAGRAPH.LEFT,
    "justifie": WD_ALIGN_PARAGRAPH.JUSTIFY, "justifié": WD_ALIGN_PARAGRAPH.JUSTIFY, "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
}


def _ajouter_lien(paragraphe, texte: str, url: str) -> None:
    identifiant = paragraphe.part.relate_to(url, RT.HYPERLINK, is_external=True)
    lien = OxmlElement("w:hyperlink")
    lien.set(qn("r:id"), identifiant)
    morceau = OxmlElement("w:r")
    proprietes = OxmlElement("w:rPr")
    couleur = OxmlElement("w:color")
    couleur.set(qn("w:val"), _theme_courant()["couleur_lien"])
    souligne = OxmlElement("w:u")
    souligne.set(qn("w:val"), "single")
    proprietes.append(couleur)
    proprietes.append(souligne)
    morceau.append(proprietes)
    contenu = OxmlElement("w:t")
    contenu.set(qn("xml:space"), "preserve")
    contenu.text = texte
    morceau.append(contenu)
    lien.append(morceau)
    paragraphe._p.append(lien)


def _poser_note(paragraphe, numero: int) -> None:
    """Pose l'appel de la note n° `numero` (1, 2, 3... dans l'ordre des appels du texte) dans `paragraphe`."""
    rendu = _RENDU.get() or {}
    notes = rendu.get("notes")
    textes = rendu.get("textes_notes") or []
    if notes is None or not 1 <= numero <= len(textes):
        return
    notes.ajouter(paragraphe, textes[numero - 1], _ajouter_texte)


def _ajouter_texte(
    paragraphe, texte: str, gras: bool = False, italique: bool = False, souligne: bool = False, barre: bool = False
) -> None:
    """Ajoute le texte au paragraphe en traduisant le gras, l'italique, le code, les liens et les formules.

    Les styles s'emboîtent : une formule ou un exposant dans du gras, de l'italique ou un titre est traduit
    aussi, il ne reste jamais en texte brut."""

    def ecrire(contenu: str, **plus):
        morceau = paragraphe.add_run(contenu)
        morceau.bold = True if (gras or plus.get("gras")) else None
        if italique or plus.get("italique"):
            morceau.italic = True
        if souligne or plus.get("souligne"):
            morceau.underline = True
        if barre or plus.get("barre"):
            morceau.font.strike = True
        return morceau

    def emboiter(contenu: str, **plus) -> None:
        _ajouter_texte(
            paragraphe, contenu, gras=gras or plus.get("gras", False), italique=italique or plus.get("italique", False),
            souligne=souligne or plus.get("souligne", False), barre=barre or plus.get("barre", False),
        )

    position = 0
    for trouve in _RE_EN_LIGNE.finditer(texte):
        if trouve.start() > position:
            ecrire(texte[position:trouve.start()])
        if trouve.group("gi") is not None:
            emboiter(trouve.group("gi"), gras=True, italique=True)
        elif trouve.group("g") is not None or trouve.group("g2") is not None:
            emboiter(trouve.group("g") or trouve.group("g2"), gras=True)
        elif trouve.group("i") is not None or trouve.group("i2") is not None:
            emboiter(trouve.group("i") or trouve.group("i2"), italique=True)
        elif trouve.group("c") is not None:
            morceau = paragraphe.add_run(trouve.group("c"))
            morceau.font.name = PARAMETRES["police_code"]
            morceau.font.size = Pt(PARAMETRES["taille_code_pt"])
        elif trouve.group("lt") is not None:
            _ajouter_lien(paragraphe, trouve.group("lt"), trouve.group("lu"))
        elif trouve.group("u") is not None:
            emboiter(trouve.group("u"), souligne=True)
        elif trouve.group("s") is not None:
            emboiter(trouve.group("s"), barre=True)
        elif trouve.group("br") is not None:
            paragraphe.add_run().add_break()
        elif trouve.group("sub") is not None:
            ecrire(trouve.group("sub")).font.subscript = True
        elif trouve.group("sup") is not None:
            ecrire(trouve.group("sup")).font.superscript = True
        elif trouve.group("mark") is not None:
            ecrire(trouve.group("mark")).font.highlight_color = WD_COLOR_INDEX.YELLOW
        elif trouve.group("note") is not None:
            _poser_note(paragraphe, int(trouve.group("note")))
        else:
            formule = _formule_omml(trouve.group("d") or trouve.group("m2") or trouve.group("m"))
            if formule is None:
                paragraphe.add_run(trouve.group(0))
            else:
                paragraphe._p.append(formule)
        position = trouve.end()
    if position < len(texte):
        ecrire(texte[position:])


def _nouvelle_numerotation(document, nom_style: str) -> int:
    """Crée une numérotation qui repart de 1, basée sur celle du style de liste donné."""
    numerotation = document.part.numbering_part.numbering_definitions._numbering
    id_style = document.styles[nom_style].element.pPr.numPr.numId.val
    id_modele = numerotation.num_having_numId(id_style).abstractNumId.val
    nouvelle = numerotation.add_num(id_modele)
    nouvelle.add_lvlOverride(ilvl=0).add_startOverride(1)
    return nouvelle.numId


def _appliquer_numerotation(paragraphe, identifiant: int) -> None:
    numerotation = paragraphe._p.get_or_add_pPr().get_or_add_numPr()
    numerotation.get_or_add_ilvl().val = 0
    numerotation.get_or_add_numId().val = identifiant


def _niveau_liste(indentation: str, pile: list) -> int:
    """Déduit le niveau d'imbrication d'un élément de liste d'après son indentation."""
    largeur = len(indentation.expandtabs(4))
    while pile and largeur < pile[-1]:
        pile.pop()
    if not pile or largeur > pile[-1]:
        pile.append(largeur)
    return min(len(pile) - 1, PARAMETRES["niveau_liste_max"] - 1)


_APRES_BORDURES = (
    "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct", "w:topLinePunct",
    "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
    "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
)


def _element_word(nom: str, **attributs):
    element = OxmlElement(f"w:{nom}")
    for cle, valeur in attributs.items():
        element.set(qn(f"w:{cle}"), str(valeur))
    return element


def _bordure_paragraphe(proprietes, cote: str, epaisseur: int, couleur: str, espace: int) -> None:
    """Trait sur un côté d'un paragraphe (ou d'un style), placé à l'endroit imposé par le format Word."""
    for ancien in proprietes.findall(qn("w:pBdr")):
        proprietes.remove(ancien)
    bordures = _element_word("pBdr")
    bordures.append(_element_word(cote, val="single", sz=epaisseur, space=espace, color=couleur))
    proprietes.insert_element_before(bordures, *_APRES_BORDURES)


def _fond_paragraphe(proprietes, couleur: str) -> None:
    proprietes.insert_element_before(
        _element_word("shd", val="clear", color="auto", fill=couleur), *_APRES_BORDURES[1:]
    )


def _habiller_styles(document, theme: dict) -> None:
    """Espacements, trait sous les titres principaux et barre des citations (nouveaux documents)."""
    styles = document.styles
    styles["Normal"].paragraph_format.line_spacing = PARAMETRES["interligne"]
    for numero, (avant, apres) in enumerate(
        zip(PARAMETRES["titres_espace_avant_pt"], PARAMETRES["titres_espace_apres_pt"])
    ):
        format_titre = styles[f"Heading {numero + 1}"].paragraph_format
        format_titre.space_before = Pt(avant)
        format_titre.space_after = Pt(apres)
    _bordure_paragraphe(
        styles["Heading 1"].element.get_or_add_pPr(), "bottom", PARAMETRES["titre1_trait"],
        theme["couleur_trait_tableau"], 3,
    )
    citation = styles["Quote"]
    citation.paragraph_format.left_indent = Cm(PARAMETRES["citation_retrait_cm"])
    citation.font.color.rgb = RGBColor.from_string(theme["couleur_citation"])
    _bordure_paragraphe(
        citation.element.get_or_add_pPr(), "left", PARAMETRES["citation_trait"], theme["couleur_accent"], 10
    )


def _definir_puces(document) -> None:
    """Puce « • » dans la police du texte : la police Symbol du modèle de base manque sur beaucoup
    d'appareils, et la puce n'apparaissait pas dans le lecteur."""
    numerotation = document.part.numbering_part.numbering_definitions._numbering
    for niveau in numerotation.xpath('.//w:lvl[w:numFmt[@w:val="bullet"]]'):
        niveau.find(qn("w:lvlText")).set(qn("w:val"), PARAMETRES["puce"])
        for polices in niveau.findall(f'{qn("w:rPr")}/{qn("w:rFonts")}'):
            polices.getparent().remove(polices)


def _bordures_paragraphe(proprietes, cotes: dict, espace: int = 6) -> None:
    """Traits sur plusieurs côtés d'un paragraphe : {côté: (épaisseur, couleur)} ; un côté absent n'a pas de trait."""
    for ancien in proprietes.findall(qn("w:pBdr")):
        proprietes.remove(ancien)
    bordures = _element_word("pBdr")
    for cote in ("top", "left", "bottom", "right"):
        if cote in cotes:
            epaisseur, couleur = cotes[cote]
            bordures.append(_element_word(cote, val="single", sz=epaisseur, space=espace, color=couleur))
        else:
            bordures.append(_element_word(cote, val="nil"))
    proprietes.insert_element_before(bordures, *_APRES_BORDURES)


def _effacer_fond_et_bordures(proprietes) -> None:
    for nom in ("w:pBdr", "w:shd"):
        for ancien in proprietes.findall(qn(nom)):
            proprietes.remove(ancien)


def _habiller_langage(document, theme: dict) -> None:
    """Structure des titres, du titre du document et des citations selon le langage visuel
    (core/langages_documents.py). Le langage classique ne change rien."""
    nom = theme.get("langage") or langages_documents.CLASSIQUE
    if nom == langages_documents.CLASSIQUE:
        return
    r = langages_documents.reglages(nom)
    styles = document.styles
    accent, principale = theme["couleur_accent"], theme["couleurs_titres"][0]
    trait, bande = theme["couleur_trait_tableau"], theme["couleur_bande_tableau"]
    blanc = langages_documents.texte_sur(principale)
    for numero in (1, 2):
        style = styles[f"Heading {numero}"]
        proprietes = style.element.get_or_add_pPr()
        genre = r["titres"]
        if genre == "souligne":
            continue
        _effacer_fond_et_bordures(proprietes)
        if genre == "barre":
            _bordures_paragraphe(proprietes, {"left": (36 if numero == 1 else 18, accent)}, 8)
            style.paragraph_format.left_indent = Pt(12)
        elif genre == "filet" and numero == 1:
            _bordures_paragraphe(proprietes, {"top": (14, accent)}, 6)
        elif genre == "centre":
            style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif genre == "bandeau":
            if numero == 1:
                _bordures_paragraphe(proprietes, {c: (4, principale) for c in ("top", "left", "bottom", "right")}, 4)
                _fond_paragraphe(proprietes, principale)
                style.font.color.rgb = RGBColor.from_string(blanc)
                style.paragraph_format.left_indent = Pt(6)
                style.paragraph_format.right_indent = Pt(6)
            else:
                _bordure_paragraphe(proprietes, "bottom", 12, accent, 3)
    titre = styles["Title"]
    proprietes = titre.element.get_or_add_pPr()
    genre = r["titre_doc"]
    if genre == "barre":
        _effacer_fond_et_bordures(proprietes)
        _bordures_paragraphe(proprietes, {"left": (48, accent)}, 10)
        titre.paragraph_format.left_indent = Pt(14)
    elif genre == "bande":
        _effacer_fond_et_bordures(proprietes)
        _bordures_paragraphe(proprietes, {c: (4, principale) for c in ("top", "left", "bottom", "right")}, 8)
        _fond_paragraphe(proprietes, principale)
        titre.font.color.rgb = RGBColor.from_string(blanc)
        titre.paragraph_format.left_indent = Pt(8)
        titre.paragraph_format.right_indent = Pt(8)
    elif genre == "centre":
        titre.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif genre == "simple":
        _effacer_fond_et_bordures(proprietes)
    citation = styles["Quote"]
    if r["citation"] == "fond":
        proprietes = citation.element.get_or_add_pPr()
        _bordure_paragraphe(proprietes, "left", 36, accent, 10)
        _fond_paragraphe(proprietes, bande)


def _habiller_titre_de_garde(paragraphe, genre: str, theme: dict) -> None:
    """Titre de la page de garde (au paragraphe, par dessus le style) selon le langage visuel."""
    if genre in ("classique", "centre") or not theme:
        return
    accent, principale = theme["couleur_accent"], theme["couleurs_titres"][0]
    proprietes = paragraphe._p.get_or_add_pPr()
    _effacer_fond_et_bordures(proprietes)
    if genre == "gauche":
        _bordures_paragraphe(proprietes, {"left": (60, accent)}, 14)
        paragraphe.paragraph_format.left_indent = Pt(18)
    elif genre == "bande":
        _bordures_paragraphe(proprietes, {c: (4, principale) for c in ("top", "left", "bottom", "right")}, 14)
        _fond_paragraphe(proprietes, principale)
        paragraphe.paragraph_format.left_indent = Pt(14)
        paragraphe.paragraph_format.right_indent = Pt(14)
        for morceau in paragraphe.runs:
            morceau.font.color.rgb = RGBColor.from_string(langages_documents.texte_sur(principale))
    elif genre == "cadre":
        _bordures_paragraphe(proprietes, {c: (24, accent) for c in ("top", "left", "bottom", "right")}, 16)
        paragraphe.paragraph_format.left_indent = Pt(20)
        paragraphe.paragraph_format.right_indent = Pt(20)


def _habiller_tableau(tableau, theme: dict) -> None:
    """Traits fins teintés, pas de bordures verticales, cellules aérées."""
    fort, fin = PARAMETRES["tableau_trait_fort"], PARAMETRES["tableau_trait_fin"]
    bordures = _element_word("tblBorders")
    genre = langages_documents.reglages(theme.get("langage"))["tableau"]
    cotes = (
        ("top", fort, theme["couleur_accent"]), ("left", 0, None), ("bottom", fort, theme["couleur_accent"]),
        ("right", 0, None), ("insideH", fin, theme["couleur_trait_tableau"]), ("insideV", 0, None),
    )
    if genre == "grille":
        trait = theme["couleur_trait_tableau"]
        cotes = tuple((c, fin, trait) for c in ("top", "left", "bottom", "right", "insideH", "insideV"))
    elif genre == "leger":
        trait = theme["couleur_trait_tableau"]
        cotes = (("top", fin, trait), ("left", 0, None), ("bottom", fin, trait), ("right", 0, None),
                 ("insideH", fin, trait), ("insideV", 0, None))
    for cote, epaisseur, couleur in cotes:
        if couleur is None:
            bordures.append(_element_word(cote, val="nil"))
        else:
            bordures.append(_element_word(cote, val="single", sz=epaisseur, space=0, color=couleur))
    marges = _element_word("tblCellMar")
    for cote, valeur in PARAMETRES["tableau_marge_cellule_twips"].items():
        marges.append(_element_word(cote, w=valeur, type="dxa"))
    proprietes = tableau._tbl.tblPr
    for element in (bordures, marges):
        proprietes.insert_element_before(element, "w:tblLook", "w:tblCaption", "w:tblDescription", "w:tblPrChange")


def _ajouter_separateur(document) -> None:
    paragraphe = document.add_paragraph()
    bordures = OxmlElement("w:pBdr")
    bas = OxmlElement("w:bottom")
    bas.set(qn("w:val"), "single")
    bas.set(qn("w:sz"), "6")
    bas.set(qn("w:space"), "1")
    bas.set(qn("w:color"), PARAMETRES["couleur_separateur"])
    bordures.append(bas)
    paragraphe._p.get_or_add_pPr().append(bordures)


def _decouper_ligne_tableau(ligne: str) -> list:
    contenu = ligne.strip()
    if contenu.startswith("|"):
        contenu = contenu[1:]
    if contenu.endswith("|") and not contenu.endswith("\\|"):
        contenu = contenu[:-1]
    return [c.replace("\\|", "|").strip() for c in re.split(r"(?<!\\)\|", contenu)]


def _alignements(ligne_separateur: str, nombre: int) -> list:
    resultat = []
    for cellule in _decouper_ligne_tableau(ligne_separateur):
        debut, fin = cellule.startswith(":"), cellule.endswith(":")
        resultat.append("centre" if debut and fin else "droite" if fin else "gauche" if debut else None)
    return (resultat + [None] * nombre)[:nombre]


def _griser_cellule(cellule, couleur: str) -> None:
    ombre = OxmlElement("w:shd")
    ombre.set(qn("w:val"), "clear")
    ombre.set(qn("w:color"), "auto")
    ombre.set(qn("w:fill"), couleur)
    cellule._tc.get_or_add_tcPr().append(ombre)


def _ajouter_tableau(document, lignes: list) -> None:
    avec_separateur = len(lignes) >= 2 and bool(_RE_SEPARATEUR_TABLEAU.match(lignes[1]))
    lignes_donnees = [_decouper_ligne_tableau(l) for i, l in enumerate(lignes) if not (avec_separateur and i == 1)]
    nombre_colonnes = max(len(l) for l in lignes_donnees)
    alignements = _alignements(lignes[1], nombre_colonnes) if avec_separateur else [None] * nombre_colonnes
    tableau = document.add_table(rows=len(lignes_donnees), cols=nombre_colonnes)
    tableau.style = "Table Grid"
    for numero_ligne, cellules in enumerate(lignes_donnees):
        entete = numero_ligne == 0
        for numero_colonne in range(nombre_colonnes):
            texte = cellules[numero_colonne] if numero_colonne < len(cellules) else ""
            cellule = tableau.cell(numero_ligne, numero_colonne)
            paragraphe = cellule.paragraphs[0]
            paragraphe.paragraph_format.space_after = Pt(PARAMETRES["espace_cellule_pt"])
            paragraphe.paragraph_format.line_spacing = 1.0
            _ajouter_texte(paragraphe, texte, gras=entete)
            alignement = alignements[numero_colonne]
            if alignement is None and not entete and _RE_NOMBRE.match(texte or "x"):
                alignement = "droite"
            if alignement == "droite":
                paragraphe.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            elif alignement == "centre":
                paragraphe.alignment = WD_ALIGN_PARAGRAPH.CENTER
            plein = langages_documents.reglages(_theme_courant().get("langage"))["tableau"] == "plein"
            if entete and plein:
                _griser_cellule(cellule, _theme_courant()["couleur_accent"])
                for morceau in paragraphe.runs:
                    morceau.font.color.rgb = RGBColor.from_string(langages_documents.texte_sur(_theme_courant()["couleur_accent"]))
            elif entete:
                _griser_cellule(cellule, _theme_courant()["couleur_entete_tableau"])
            elif numero_ligne % 2 == 0:
                _griser_cellule(cellule, _theme_courant()["couleur_bande_tableau"])
    _habiller_tableau(tableau, _theme_courant())
    for numero_ligne, ligne in enumerate(tableau.rows):
        proprietes = ligne._tr.get_or_add_trPr()
        proprietes.append(OxmlElement("w:cantSplit"))  # une ligne ne se coupe pas entre deux pages
        if numero_ligne == 0:
            proprietes.append(OxmlElement("w:tblHeader"))  # l'en-tête se répète en haut de chaque page


def _ajouter_numeros_de_page(section, pied=None) -> None:
    paragraphe = (pied if pied is not None else section.footer).paragraphs[0]
    paragraphe.alignment = WD_ALIGN_PARAGRAPH.CENTER
    champ = OxmlElement("w:fldSimple")
    champ.set(qn("w:instr"), "PAGE")
    morceau = OxmlElement("w:r")
    contenu = OxmlElement("w:t")
    contenu.text = "1"
    morceau.append(contenu)
    champ.append(morceau)
    paragraphe._p.append(champ)


# --- Thème, page de garde, sommaire, formules, images (12/12/2026) -------------------------------

def _eclaircir(hexa: str, part: float) -> str:
    """Mélange la couleur avec du blanc (part=0.85 : une teinte très claire de la même couleur)."""
    return melange(hexa, "FFFFFF", part)


def _police_valide(nom, defaut: str) -> str:
    cle = str(nom or "").strip().lower()
    return next((p for p in PARAMETRES["polices"] if p.lower() == cle), defaut)


def _resoudre_theme(couleurs, police="", police_titres="", titre="", langage="") -> dict:
    """Apparence du document à partir des couleurs choisies par l'IA, lisibles sur la page blanche."""
    couleurs = couleurs if isinstance(couleurs, dict) else {}
    principale = couleur_valide(couleurs.get("principale")) or couleur_de_secours(titre)
    accent = couleur_valide(couleurs.get("accent")) or principale
    texte = lisible(couleur_valide(couleurs.get("texte")) or PARAMETRES["texte_defaut"], "FFFFFF")
    ecrite = lisible(principale, "FFFFFF")
    secondaire = lisible(melange(ecrite, texte, 0.4), "FFFFFF")
    police = _police_valide(police, PARAMETRES["police"])
    return {
        "police": police,
        "police_titres": _police_valide(police_titres, police),
        "couleur_texte": texte,
        "couleur_titre_document": ecrite,
        "couleurs_titres": [ecrite, ecrite, secondaire, secondaire],
        "couleur_accent": accent,
        "couleur_entete_tableau": _eclaircir(accent, 0.85),
        "couleur_trait_tableau": _eclaircir(accent, PARAMETRES["tableau_part_blanc_trait"]),
        "couleur_bande_tableau": _eclaircir(accent, PARAMETRES["tableau_part_blanc_bande"]),
        "couleur_citation": secondaire,
        "couleur_lien": ecrite,
        "taille_titre_document_pt": PARAMETRES["taille_titre_document_pt"],
        "tailles_titres_pt": PARAMETRES["tailles_titres_pt"],
        "choix": {"texte": texte, "principale": principale, "accent": accent},
        "langage": langages_documents.nom_valide(langage) or langages_documents.CLASSIQUE,
    }


def _theme_courant() -> dict:
    rendu = _RENDU.get()
    return rendu["theme"] if rendu else _resoudre_theme({})


def _langue_valide(langue) -> str:
    """Langue demandée si on a ses textes (table Supabase ou repli du code), sinon la langue par défaut."""
    cle = str(langue or "").strip().lower()[:2]
    if cle in PARAMETRES["libelles"] or cle in langues_disponibles():
        return cle
    return PARAMETRES["langue_defaut"]


def _libelle(cle: str) -> str:
    """Texte visible écrit dans le document : lu dans Supabase (table textes_documents), repli du code sinon."""
    rendu = _RENDU.get()
    langue = rendu["langue"] if rendu else PARAMETRES["langue_defaut"]
    repli = PARAMETRES["libelles"].get(langue, PARAMETRES["libelles"][PARAMETRES["langue_defaut"]]).get(cle, "")
    return texte_document(cle, langue, repli)


def _definir_police(style, nom: str) -> None:
    """Fixe la police d'un style et retire le renvoi à la police du thème Office, qui l'emporterait."""
    polices = style.element.get_or_add_rPr().get_or_add_rFonts()
    for attribut in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        polices.set(qn(attribut), nom)
    for attribut in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if polices.get(qn(attribut)) is not None:
            del polices.attrib[qn(attribut)]


def _aligner_styles_lies(styles) -> None:
    """Recopie l'allure de chaque style de titre dans son style caractère lié (Heading1Char, TitleChar...).

    Le modèle Word de base garde sur ces styles liés la couleur bleue d'origine et la police du thème Office.
    Word ne les applique pas à un paragraphe de titre, mais d'autres lecteurs le font par dessus la couleur
    choisie : le lecteur de Classinus (docx-preview) affichait donc des titres bleus. Les deux styles disent
    maintenant la même chose, quel que soit le lecteur.
    """
    par_id = {style.style_id: style for style in styles}
    for nom in ("Title", "Subtitle", *[f"Heading {numero}" for numero in range(1, 10)]):
        try:
            style = styles[nom]
        except KeyError:
            continue
        lien = style.element.find(qn("w:link"))
        source = style.element.find(qn("w:rPr"))
        lie = par_id.get(lien.get(qn("w:val"))) if lien is not None else None
        if lie is None or source is None:
            continue
        for ancien in lie.element.findall(qn("w:rPr")):
            lie.element.remove(ancien)
        lie.element.append(copy.deepcopy(source))


def _appliquer_theme(document, theme: dict) -> None:
    styles = document.styles
    normal = styles["Normal"]
    if theme.get("police"):
        _definir_police(normal, theme["police"])
    if theme.get("taille_police_pt"):
        normal.font.size = Pt(theme["taille_police_pt"])
    if theme.get("couleur_texte"):
        normal.font.color.rgb = RGBColor.from_string(theme["couleur_texte"])
    police_titres = theme.get("police_titres") or theme.get("police")

    titre = styles["Title"]
    if police_titres:
        _definir_police(titre, police_titres)
    if theme.get("couleur_titre_document"):
        titre.font.color.rgb = RGBColor.from_string(theme["couleur_titre_document"])
    if theme.get("taille_titre_document_pt"):
        titre.font.size = Pt(theme["taille_titre_document_pt"])
    if theme.get("couleur_accent"):
        for bordure in titre.element.xpath("./w:pPr/w:pBdr/w:bottom"):
            bordure.set(qn("w:color"), theme["couleur_accent"])
            if bordure.get(qn("w:themeColor")) is not None:
                del bordure.attrib[qn("w:themeColor")]
        sous_titre = styles["Subtitle"]
        sous_titre.font.color.rgb = RGBColor.from_string(lisible(theme["couleur_accent"], "FFFFFF"))
        if police_titres:
            _definir_police(sous_titre, police_titres)

    couleurs = theme.get("couleurs_titres") or []
    tailles = theme.get("tailles_titres_pt") or []
    for numero in range(4):
        style = styles[f"Heading {numero + 1}"]
        if police_titres:
            _definir_police(style, police_titres)
        if numero < len(couleurs):
            style.font.color.rgb = RGBColor.from_string(couleurs[numero])
        if numero < len(tailles):
            style.font.size = Pt(tailles[numero])

    # Les niveaux 5 à 9 ne sont pas produits par le générateur, mais un Word continué ou modifié peut en
    # contenir : ils prennent la couleur et la police du niveau 4 au lieu du bleu du modèle de base.
    for numero in range(4, 9):
        style = styles[f"Heading {numero + 1}"]
        if police_titres:
            _definir_police(style, police_titres)
        if couleurs:
            style.font.color.rgb = RGBColor.from_string(couleurs[min(3, len(couleurs) - 1)])

    _aligner_styles_lies(styles)


def _texte_pour_memoire(texte, longueur_max: int) -> str:
    """Texte rendu sûr pour la ligne de propriétés `cle=valeur;cle=valeur` : sans `;`, `=` ni `|`, sur une ligne."""
    propre = re.sub(r"[;=|\r\n\t]+", " ", str(texte or ""))
    return re.sub(r"\s+", " ", propre).strip()[:longueur_max]


def _memoriser_options(
    document, theme: dict, langue: str, mise_en_page: dict = None, en_tete: str = "", exigences=None
) -> None:
    """Garde couleurs, polices, langue et mise en page dans les propriétés du fichier, pour continuer le document."""
    mise_en_page = mise_en_page or _mise_en_page_courante()
    paires = {
        **theme["choix"], "police": theme["police"], "titres": theme["police_titres"], "langue": langue,
        "orientation": mise_en_page["orientation"], "marge": mise_en_page["marge_cm"],
        "taille": mise_en_page["taille_police_pt"], "interligne": mise_en_page["interligne"],
        "langage": theme.get("langage") or langages_documents.CLASSIQUE,
    }
    en_tete = _texte_pour_memoire(en_tete, PARAMETRES["en_tete_texte_max"])
    if en_tete:
        paires["entete"] = en_tete
    retenues = [
        _texte_pour_memoire(e, PARAMETRES["exigence_longueur_max"])
        for e in list(exigences or [])[: PARAMETRES["exigences_max"]]
    ]
    retenues = [e for e in retenues if e]
    if retenues:
        paires["exigences"] = "|".join(retenues)
    document.core_properties.comments = PARAMETRES["marque_options"] + ";".join(f"{c}={v}" for c, v in paires.items())


def _lire_options(document) -> dict:
    texte = document.core_properties.comments or ""
    options = dict.fromkeys(
        (
            "texte", "principale", "accent", "police", "titres", "langue", "orientation", "marge", "taille",
            "interligne", "entete", "exigences", "langage",
        ), ""
    )
    if texte.startswith(PARAMETRES["marque_options"]):
        for paire in texte[len(PARAMETRES["marque_options"]):].split(";"):
            cle, _, valeur = paire.partition("=")
            if cle in options:
                options[cle] = valeur
    return options


def _nettoyer_formule(formule) -> None:
    """Corrige ce que la conversion MathML vers OMML produit de moins propre pour Word.

    1. Les boîtes <m:box> sans réglage, ajoutées partout par la conversion, sont retirées : leur contenu
       prend leur place (elles alourdissent l'équation et empêchent Word de la mettre en forme normalement).
    2. Une racine sans indice (<m:rad> sans <m:deg>) reçoit l'indice vide que Word exige, sinon le fichier
       peut être signalé comme endommagé.
    """
    for boite in reversed(list(formule.iter(qn("m:box")))):
        if boite.find(qn("m:boxPr")) is not None:
            continue
        parent = boite.getparent()
        position = parent.index(boite)
        contenu = boite.find(qn("m:e"))
        for decalage, enfant in enumerate(list(contenu) if contenu is not None else []):
            parent.insert(position + decalage, enfant)
        parent.remove(boite)
    for racine in formule.iter(qn("m:rad")):
        if racine.find(qn("m:deg")) is None:
            reglages = OxmlElement("m:radPr")
            masquer = OxmlElement("m:degHide")
            masquer.set(qn("m:val"), "1")
            reglages.append(masquer)
            racine.insert(0, reglages)
            racine.insert(1, OxmlElement("m:deg"))


def _element_math(nom: str, *enfants, valeur: str = None):
    element = OxmlElement(f"m:{nom}")
    if valeur is not None:
        element.set(qn("m:val"), valeur)
    for enfant in enfants:
        element.append(enfant)
    return element


def _argument(nom: str, source):
    """Nouvel argument <m:nom> qui reprend le contenu de l'argument `source`."""
    return _element_math(nom, *(list(source) if source is not None else []))


def _barre(position: str, contenu):
    reglages = _element_math("barPr", _element_math("pos", valeur=position))
    return _element_math("bar", reglages, _argument("e", contenu))


def _caractere_seul(argument):
    """Le texte <m:t> d'un argument fait d'un seul caractère, sinon None."""
    enfants = list(argument) if argument is not None else []
    if len(enfants) != 1 or enfants[0].tag != qn("m:r"):
        return None
    textes = enfants[0].findall(qn("m:t"))
    return textes[0] if len(textes) == 1 and len(textes[0].text or "") == 1 else None


def _remplacer_accents(formule) -> None:
    """Réécrit les accents et les annotations placés au dessus ou au dessous d'une expression.

    La conversion les produit en <m:limUpp>, <m:limLow> ou <m:groupChr>. Le lecteur de Classinus
    (docx-preview) n'affiche pas du tout <m:limUpp> ni <m:acc> : la lettre disparaissait avec son accent.
    Une lettre seule reçoit donc un signe combinant, une barre devient une vraie barre <m:bar>.
    """
    accents = PARAMETRES["accents_formules"]
    barres = PARAMETRES["barres_formules"]
    for element in reversed(list(formule.iter(qn("m:limUpp"), qn("m:limLow"), qn("m:groupChr")))):
        base = element.find(qn("m:e"))
        en_haut = element.tag != qn("m:limLow")
        if element.tag == qn("m:groupChr"):
            signe = "".join(c.get(qn("m:val")) or "" for c in element.iter(qn("m:chr")) if c.getparent().getparent() is element)
            position = element.find(f'{qn("m:groupChrPr")}/{qn("m:pos")}')
            en_haut = position is not None and position.get(qn("m:val")) == "top"
            if not en_haut:
                continue
        else:
            limite = element.find(qn("m:lim"))
            signe = "".join(t.text or "" for t in limite.iter(qn("m:t"))) if limite is not None else ""
        nouveau = None
        lettre = _caractere_seul(base)
        if signe in barres:
            nouveau = _barre("top" if en_haut else "bot", base)
        elif en_haut and signe in accents and lettre is not None:
            lettre.text += accents[signe]
            nouveau = base[0]
        elif element.tag == qn("m:limUpp") and signe in accents:
            reglages = _element_math(
                "groupChrPr", _element_math("chr", valeur=signe), _element_math("pos", valeur="top")
            )
            nouveau = _element_math("groupChr", reglages, _argument("e", base))
        elif element.tag == qn("m:limUpp"):
            # Annotation libre (\overset, \xrightarrow) : deux lignes empilées, affichées partout
            lignes = [_element_math("mr", _argument("e", element.find(qn(f"m:{nom}")))) for nom in ("lim", "e")]
            nouveau = _element_math("m", *lignes)
        if nouveau is not None:
            element.getparent().replace(element, nouveau)


def _ecrire_limites(formule) -> None:
    """lim, max, min... avec leur indice deviennent une fonction Word : l'indice se place sous le mot et
    LibreOffice n'affiche plus de point d'interrogation renversé autour de la formule."""
    for indice in list(formule.iter(qn("m:sSub"))):
        base = indice.find(qn("m:e"))
        nom = "".join(t.text or "" for t in base.iter(qn("m:t"))) if base is not None else ""
        suivant = indice.getnext()
        if nom not in PARAMETRES["operateurs_limites"] or suivant is None:
            continue
        sous = indice.find(qn("m:sub"))
        limite = _element_math("limLow", _argument("e", base), _argument("lim", sous))
        fonction = _element_math("func", _element_math("fName", limite))
        indice.getparent().replace(indice, fonction)
        fonction.append(_element_math("e", suivant))


def _grouper_arguments(formule) -> None:
    """Regroupe dans une boîte les indices et exposants de plusieurs éléments.

    Sans cela, le lecteur de Classinus les empile l'un sous l'autre (x, puis la flèche, puis 0).
    """
    for argument in list(formule.iter(qn("m:sub"), qn("m:sup"), qn("m:lim"))):
        enfants = list(argument)
        if len(enfants) < 2:
            continue
        argument.append(_element_math("box", _element_math("boxPr"), _element_math("e", *enfants)))


def _formule_omml(latex):
    """Convertit du LaTeX en équation Word (élément <m:oMath>). Renvoie None si la conversion échoue."""
    latex = (latex or "").strip()
    if not latex or len(latex) > PARAMETRES["formule_longueur_max"]:
        return None
    try:
        import latex2mathml.converter as vers_mathml
        import mathml2omml

        omml = mathml2omml.convert(vers_mathml.convert(latex))
        # La librairie oublie de fermer <m:groupChrPr> pour \vec, \bar, \overrightarrow : on le ferme.
        omml = re.sub(r"(<m:groupChrPr>(?:(?!</m:groupChrPr>).)*?)</m:groupChr>(?=<m:e>)", r"\1</m:groupChrPr>", omml)
        racine = parse_xml(
            '<w:racine xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">' + omml + "</w:racine>"
        )
        formule = racine[0]
        _nettoyer_formule(formule)
        _remplacer_accents(formule)
        _ecrire_limites(formule)
        _grouper_arguments(formule)
        return formule
    except Exception as erreur:
        logging.warning(f"WORD FORMULE IGNOREE ({latex[:80]}) : {erreur}")
        return None


def _lire_formule_affichee(lignes: list, i: int):
    """Formule seule sur ses lignes ($$ ... $$ ou \\[ ... \\]). Renvoie (latex, ligne suivante) ou None."""
    debut = lignes[i].strip()
    if debut.startswith("$$"):
        ouvrant, fermant = "$$", "$$"
    elif debut.startswith("\\["):
        ouvrant, fermant = "\\[", "\\]"
    else:
        return None
    reste = debut[len(ouvrant):]
    morceaux = []
    j = i
    while True:
        if fermant in reste:
            avant, _, apres = reste.partition(fermant)
            if apres.strip():
                return None
            morceaux.append(avant)
            return " ".join(m.strip() for m in morceaux if m.strip()), j + 1
        morceaux.append(reste)
        j += 1
        if j >= len(lignes) or j - i > PARAMETRES["formule_lignes_max"]:
            return None
        reste = lignes[j]


_RE_NUMERO_FORMULE = re.compile(r"\\tag(\*?)\s*\{([^{}]*)\}")


def _separer_numero_formule(latex: str):
    """Sépare le numéro d'une formule écrite avec \\tag{1.4} (comme en LaTeX : numéro entre parenthèses, sans
    parenthèses avec \\tag*). Renvoie (formule sans le numéro, texte du numéro ou None)."""
    trouves = list(_RE_NUMERO_FORMULE.finditer(latex or ""))
    if not trouves:
        return latex, None
    formule = _RE_NUMERO_FORMULE.sub("", latex).strip()
    numero = trouves[-1].group(2).strip()
    if not formule or not numero:
        return latex, None
    return formule, (numero if trouves[-1].group(1) else f"({numero})")


def _largeur_colonne_cm() -> float:
    """Largeur du texte à l'endroit où l'on écrit : la page entière, ou une colonne si des colonnes sont ouvertes."""
    rendu = _RENDU.get() or {}
    nombre = max(1, int(rendu.get("colonnes") or 1))
    utile = _mise_en_page_courante()["largeur_utile_cm"]
    return (utile - PARAMETRES["colonnes_espace_cm"] * (nombre - 1)) / nombre


def _dernier_bloc_est_tableau(document) -> bool:
    blocs = [e for e in document.element.body if e.tag != qn("w:sectPr")]
    return bool(blocs) and blocs[-1].tag == qn("w:tbl")


def _ajouter_formule_numerotee(document, formule, numero: str) -> list:
    """Formule centrée avec son numéro collé au bord droit : un tableau sans trait d'une ligne et deux cases
    (la formule, puis le numéro). Renvoie les deux paragraphes."""
    if _dernier_bloc_est_tableau(document):
        # Deux tableaux qui se touchent n'en feraient qu'un dans Word : un paragraphe minuscule les sépare.
        _paragraphe_invisible(document.add_paragraph())
    largeur = _largeur_colonne_cm()
    largeur_numero = min(PARAMETRES["equation_numero_largeur_cm"], largeur / 3)
    largeurs = (largeur - largeur_numero, largeur_numero)
    tableau = document.add_table(rows=1, cols=2)
    tableau.autofit = False
    for colonne, taille in zip(tableau.columns, largeurs):
        colonne.width = Cm(taille)
    for cellule, taille in zip(tableau.rows[0].cells, largeurs):
        cellule.width = Cm(taille)
        cellule.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    tableau.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    paragraphe_formule = tableau.cell(0, 0).paragraphs[0]
    paragraphe_numero = tableau.cell(0, 1).paragraphs[0]
    for paragraphe in (paragraphe_formule, paragraphe_numero):
        paragraphe.paragraph_format.space_after = Pt(PARAMETRES["espace_cellule_pt"])
        paragraphe.paragraph_format.line_spacing = 1.0
    bloc = OxmlElement("m:oMathPara")
    bloc.append(formule)
    paragraphe_formule._p.append(bloc)
    paragraphe_numero.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paragraphe_numero.add_run(numero)
    return [paragraphe_formule, paragraphe_numero]


def _ajouter_formule_affichee(document, latex: str) -> list:
    """Écrit une formule seule sur sa ligne. Avec \\tag{...}, le numéro s'affiche à droite. Renvoie les paragraphes
    écrits (pour les habiller : encadré, espace avant)."""
    formule_seule, numero = _separer_numero_formule(latex)
    formule = _formule_omml(formule_seule)
    if formule is not None and numero:
        return _ajouter_formule_numerotee(document, formule, numero)
    paragraphe = document.add_paragraph()
    if formule is None:
        paragraphe.add_run(f"$${latex}$$")
        return [paragraphe]
    bloc = OxmlElement("m:oMathPara")
    bloc.append(formule)
    paragraphe._p.append(bloc)
    return [paragraphe]


def _avertir(message: str) -> None:
    rendu = _RENDU.get()
    if rendu is not None and message not in rendu["avertissements"]:
        rendu["avertissements"].append(message)


def _telecharger_image(url: str) -> bytes:
    from core import requests_externe_sur
    from core.securite_url import valider_url_externe

    valider_url_externe(url)
    reponse = requests_externe_sur.get(
        url, timeout=PARAMETRES["image_delai_s"], stream=True, headers={"User-Agent": PARAMETRES["image_agent"]},
    )
    try:
        reponse.raise_for_status()
        contenu = bytearray()
        for bloc in reponse.iter_content(65536):
            contenu.extend(bloc)
            if len(contenu) > PARAMETRES["image_octets_max"]:
                raise ValueError("image trop lourde")
        return bytes(contenu)
    finally:
        reponse.close()


def _preparer_image(octets: bytes):
    """Renvoie (octets PNG ou JPEG, largeur, hauteur). Les autres formats sont convertis en PNG."""
    from PIL import Image

    image = Image.open(io.BytesIO(octets))
    largeur, hauteur = image.size
    if largeur * hauteur > PARAMETRES["image_pixels_total_max"]:
        raise ValueError("image trop grande")
    maximum = PARAMETRES["image_pixels_max"]
    if (image.format or "").upper() in ("PNG", "JPEG") and image.mode != "CMYK" and max(largeur, hauteur) <= maximum:
        return octets, largeur, hauteur
    if max(largeur, hauteur) > maximum:
        image.thumbnail((maximum, maximum))
    if image.mode not in ("RGB", "RGBA", "L", "LA", "P"):
        image = image.convert("RGBA")
    tampon = io.BytesIO()
    image.save(tampon, format="PNG")
    return tampon.getvalue(), image.size[0], image.size[1]


def _ajouter_image(document, alt: str, url: str) -> None:
    rendu = _RENDU.get() or {"images": 0, "debut": time.monotonic()}
    try:
        if rendu["images"] >= PARAMETRES["images_max"]:
            raise RuntimeError("nombre maximal d'images atteint")
        if time.monotonic() - rendu["debut"] > PARAMETRES["images_budget_s"]:
            raise RuntimeError("temps maximal de chargement des images atteint")
        octets, largeur, hauteur = _preparer_image(_telecharger_image(url))
        largeur_utile_cm = PARAMETRES["largeur_page_mm"] / 10 - 2 * PARAMETRES["marge_cm"]
        largeur_cm = min(largeur_utile_cm, PARAMETRES["image_hauteur_max_cm"] * largeur / hauteur)
        document.add_picture(io.BytesIO(octets), width=Cm(largeur_cm))
        document.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        rendu["images"] += 1
        if alt:
            legende = document.add_paragraph()
            legende.alignment = WD_ALIGN_PARAGRAPH.CENTER
            morceau = legende.add_run(alt)
            morceau.italic = True
            morceau.font.size = Pt(PARAMETRES["legende_taille_pt"])
    except Exception as erreur:
        logging.warning(f"WORD IMAGE IGNOREE ({url}) : {erreur}")
        _avertir(f"L'image {url} n'a pas pu être ajoutée au document ({erreur}).")
        paragraphe = document.add_paragraph()
        morceau = paragraphe.add_run(_libelle("image_indisponible").format(alt=alt or url))
        morceau.italic = True


def _identifiant_signet_suivant(document) -> int:
    existants = [int(v) for v in document.element.body.xpath(".//w:bookmarkStart/@w:id") if str(v).isdigit()]
    return max(existants, default=0) + 1


def _creer_signet(identifiant: int, nom: str = None):
    debut = OxmlElement("w:bookmarkStart")
    debut.set(qn("w:id"), str(identifiant))
    debut.set(qn("w:name"), nom)
    fin = OxmlElement("w:bookmarkEnd")
    fin.set(qn("w:id"), str(identifiant))
    return debut, fin


def _ajouter_emplacement_sommaire(document) -> None:
    """Paragraphe vide, marqué par un signet : le sommaire sera écrit à cet endroit à la fin de la construction."""
    paragraphe = document.add_paragraph()
    debut, fin = _creer_signet(_identifiant_signet_suivant(document), PARAMETRES["signet_sommaire"])
    paragraphe._p.append(debut)
    paragraphe._p.append(fin)


def _region_sommaire(document):
    """Éléments (paragraphes) occupés par le sommaire ou son emplacement, ou None s'il n'y en a pas."""
    nom = PARAMETRES["signet_sommaire"]
    corps = document.element.body
    trouves = corps.xpath(f'./w:p[w:bookmarkStart[@w:name="{nom}"]]')
    if not trouves:
        return None
    premier = trouves[0]
    identifiant = premier.xpath(f'./w:bookmarkStart[@w:name="{nom}"]/@w:id')[0]
    region = [premier]
    courant = premier
    while not courant.xpath(f'./w:bookmarkEnd[@w:id="{identifiant}"]'):
        courant = courant.getnext()
        if courant is None:
            return [premier]
        region.append(courant)
    return region


def _titres_du_document(document, niveau_max: int) -> list:
    resultat = []
    for paragraphe in document.paragraphs:
        nom_style = paragraphe.style.name if paragraphe.style is not None else ""
        trouve = re.fullmatch(r"Heading (\d)", nom_style)
        if trouve and int(trouve.group(1)) <= niveau_max and paragraphe.text.strip():
            resultat.append((int(trouve.group(1)), paragraphe.text.strip(), paragraphe))
    return resultat


def _signet_du_titre(document, paragraphe) -> str:
    prefixe = PARAMETRES["signet_prefixe"]
    existants = paragraphe._p.xpath(f'./w:bookmarkStart[starts-with(@w:name, "{prefixe}")]/@w:name')
    if existants:
        return str(existants[0])
    identifiant = _identifiant_signet_suivant(document)
    nom = f"{prefixe}{identifiant:08d}"
    debut, fin = _creer_signet(identifiant, nom)
    proprietes = paragraphe._p.pPr
    if proprietes is not None:
        proprietes.addnext(debut)
    else:
        paragraphe._p.insert(0, debut)
    paragraphe._p.append(fin)
    return nom


def _ajouter_champ(paragraphe, type_champ: str) -> None:
    morceau = OxmlElement("w:r")
    champ = OxmlElement("w:fldChar")
    champ.set(qn("w:fldCharType"), type_champ)
    morceau.append(champ)
    paragraphe._p.append(morceau)


def _ajouter_instruction_champ(paragraphe, instruction: str) -> None:
    morceau = OxmlElement("w:r")
    texte = OxmlElement("w:instrText")
    texte.set(qn("xml:space"), "preserve")
    texte.text = instruction
    morceau.append(texte)
    paragraphe._p.append(morceau)


def _ajouter_numero_de_page_sommaire(paragraphe, signet: str) -> None:
    """Tabulation à points, puis champ PAGEREF vers le titre : Word recalcule le numéro (F9 ou impression).
    Le numéro écrit dans le champ (vide ici) est rempli par renseigner_numeros_sommaire."""
    tabulation = OxmlElement("w:r")
    tabulation.append(OxmlElement("w:tab"))
    paragraphe._p.append(tabulation)
    _ajouter_champ(paragraphe, "begin")
    _ajouter_instruction_champ(paragraphe, f" PAGEREF {signet} \\h ")
    _ajouter_champ(paragraphe, "separate")
    resultat = OxmlElement("w:r")
    texte = OxmlElement("w:t")
    texte.text = ""
    resultat.append(texte)
    paragraphe._p.append(resultat)
    _ajouter_champ(paragraphe, "end")


def document_a_un_sommaire(contenu_docx: bytes) -> bool:
    document = docx_lib.Document(io.BytesIO(contenu_docx))
    return bool(_region_sommaire_ecrit(document))


def _texte_normalise(texte: str) -> str:
    return re.sub(r"\s+", " ", texte or "").strip().lower()


def renseigner_numeros_sommaire(contenu_docx: bytes, pages_pdf: list) -> bytes:
    """Écrit dans le sommaire le vrai numéro de page de chaque titre.

    `pages_pdf` : le texte de chaque page du PDF obtenu en convertissant ce même fichier (LibreOffice).
    Un titre introuvable (formule dans le titre, par exemple) garde un numéro vide : jamais un numéro inventé.
    Sans sommaire, renvoie le fichier tel quel.
    """
    document = docx_lib.Document(io.BytesIO(contenu_docx))
    region = _region_sommaire_ecrit(document)
    if not region:
        return contenu_docx
    entrees = []  # (paragraphe du sommaire, texte du titre)
    for paragraphe in region:
        reference = paragraphe._p.xpath('.//w:instrText[contains(., "PAGEREF")]')
        if not reference:
            continue
        signet = reference[0].text.split()[1]
        titre = paragraphe._p.xpath(f'./w:hyperlink[@w:anchor="{signet}"]//w:t')
        entrees.append((paragraphe, _texte_normalise("".join(t.text or "" for t in titre))))
    if not entrees:
        return contenu_docx
    pages = [_texte_normalise(t) for t in pages_pdf]
    # Le sommaire occupe lui aussi des pages : le corps commence après la dernière page qui porte son dernier titre.
    debut_sommaire = next((i for i, t in enumerate(pages) if _texte_normalise(_libelle("sommaire")) in t), 0)
    dernier = entrees[-1][1]
    fin_sommaire = next((i for i in range(debut_sommaire, len(pages)) if dernier and dernier in pages[i]), debut_sommaire)
    courante = fin_sommaire + 1
    for paragraphe, titre in entrees:
        trouvee = next((i for i in range(courante, len(pages)) if titre and titre in pages[i]), None)
        if trouvee is None:
            continue
        courante = trouvee
        champ = paragraphe._p.xpath('./w:r[w:fldChar[@w:fldCharType="separate"]]')
        if champ:
            cible = champ[-1].getnext()
            textes = cible.xpath("./w:t") if cible is not None else []
            if textes:
                textes[0].text = str(trouvee + 1)
    flux = io.BytesIO()
    document.save(flux)
    return flux.getvalue()


def _region_sommaire_ecrit(document) -> list:
    """Paragraphes du sommaire déjà écrit (ceux qui portent un champ PAGEREF)."""
    return [p for p in document.paragraphs if p._p.xpath('.//w:instrText[contains(., "PAGEREF")]')]


def _finaliser_sommaire(document, theme: dict) -> None:
    """Écrit (ou réécrit) le sommaire à l'emplacement réservé, d'après tous les titres du document.

    Chaque entrée est un lien vers son titre, suivi d'une tabulation à points et d'un champ PAGEREF (numéro de
    page). Le numéro est laissé vide ici : generer_docx le remplit d'après la pagination réelle (renseigner_
    numeros_sommaire), et Word le recalcule seul (F9 ou impression). Jamais de numéro inventé.
    """
    region = _region_sommaire(document)
    if region is None:
        return
    entrees = _titres_du_document(document, PARAMETRES["sommaire_niveau_max"])
    if not entrees:
        return
    nom_signet = PARAMETRES["signet_sommaire"]
    ancre = region[0]
    identifiant = int(ancre.xpath(f'./w:bookmarkStart[@w:name="{nom_signet}"]/@w:id')[0])
    signets = [_signet_du_titre(document, paragraphe) for _, _, paragraphe in entrees]

    nouveaux = []
    entete = document.add_paragraph()
    entete.paragraph_format.space_after = Pt(PARAMETRES["espace_apres_pt"] * 2)
    morceau = entete.add_run(_libelle("sommaire"))
    morceau.bold = True
    morceau.font.size = Pt(PARAMETRES["sommaire_titre_pt"])
    couleurs = theme.get("couleurs_titres") or []
    if couleurs:
        morceau.font.color.rgb = RGBColor.from_string(couleurs[0])
    if theme.get("police_titres"):
        morceau.font.name = theme["police_titres"]
    nouveaux.append(entete)

    for rang, ((niveau, texte, _), signet) in enumerate(zip(entrees, signets)):
        paragraphe = document.add_paragraph()
        paragraphe.paragraph_format.left_indent = Cm(PARAMETRES["sommaire_retrait_cm"] * (niveau - 1))
        paragraphe.paragraph_format.space_after = Pt(PARAMETRES["sommaire_espace_pt"])
        paragraphe.paragraph_format.tab_stops.add_tab_stop(
            Cm(_mise_en_page_courante()["largeur_utile_cm"]), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
        )
        if rang == 0:
            _ajouter_champ(paragraphe, "begin")
            _ajouter_instruction_champ(
                paragraphe, f' TOC \\o "1-{PARAMETRES["sommaire_niveau_max"]}" \\h \\z '
            )
            _ajouter_champ(paragraphe, "separate")
        lien = OxmlElement("w:hyperlink")
        lien.set(qn("w:anchor"), signet)
        lien.set(qn("w:history"), "1")
        execution = OxmlElement("w:r")
        contenu = OxmlElement("w:t")
        contenu.set(qn("xml:space"), "preserve")
        contenu.text = texte
        execution.append(contenu)
        lien.append(execution)
        paragraphe._p.append(lien)
        _ajouter_numero_de_page_sommaire(paragraphe, signet)
        if rang == len(entrees) - 1:
            _ajouter_champ(paragraphe, "end")
        nouveaux.append(paragraphe)

    saut = document.add_paragraph()
    saut.add_run().add_break(WD_BREAK.PAGE)
    nouveaux.append(saut)

    debut, fin = _creer_signet(identifiant, nom_signet)
    proprietes = nouveaux[0]._p.pPr
    if proprietes is not None:
        proprietes.addnext(debut)
    else:
        nouveaux[0]._p.insert(0, debut)
    nouveaux[-1]._p.append(fin)
    for paragraphe in nouveaux:
        element = paragraphe._p
        element.getparent().remove(element)
        ancre.addprevious(element)
    for ancien in region:
        ancien.getparent().remove(ancien)


def _ajouter_page_de_garde(document, titre, sous_titre, auteur, date, theme: dict = None) -> bool:
    genre = langages_documents.reglages((theme or {}).get("langage"))["garde"]
    centre = WD_ALIGN_PARAGRAPH.LEFT if genre in ("gauche", "bande") else WD_ALIGN_PARAGRAPH.CENTER
    ajoute = False
    if titre:
        paragraphe = document.add_heading(str(titre), level=0)
        paragraphe.alignment = centre
        paragraphe.paragraph_format.space_before = Cm(PARAMETRES["garde_espace_avant_cm"])
        _habiller_titre_de_garde(paragraphe, genre, theme or {})
        ajoute = True
    if sous_titre and str(sous_titre).strip():
        paragraphe = document.add_paragraph(str(sous_titre).strip(), style="Subtitle")
        paragraphe.alignment = centre
        for morceau in paragraphe.runs:
            morceau.font.size = Pt(PARAMETRES["garde_taille_sous_titre_pt"])
        ajoute = True
    for texte in (auteur, date):
        if texte and str(texte).strip():
            paragraphe = document.add_paragraph()
            paragraphe.alignment = centre
            paragraphe.paragraph_format.space_before = Pt(PARAMETRES["garde_espace_entre_pt"])
            morceau = paragraphe.add_run(str(texte).strip())
            morceau.font.size = Pt(PARAMETRES["garde_taille_auteur_pt"])
            ajoute = True
    if ajoute:
        document.add_page_break()
    return ajoute


def _ajouter_en_tete(document, texte: str, theme: dict, avec_page_de_garde: bool) -> None:
    """En-tête courant : une ligne discrète en haut de chaque page (le titre court du document, par exemple).
    Avec une page de garde, celle-ci n'a pas d'en-tête mais garde son numéro de page."""
    texte = re.sub(r"\s+", " ", str(texte or "")).strip()[: PARAMETRES["en_tete_texte_max"]]
    if not texte:
        return
    section = document.sections[0]
    if avec_page_de_garde:
        section.different_first_page_header_footer = True
        _ajouter_numeros_de_page(section, section.first_page_footer)
    paragraphe = section.header.paragraphs[0]
    paragraphe.alignment = WD_ALIGN_PARAGRAPH.CENTER
    couleur_texte = theme.get("couleur_texte") or PARAMETRES["texte_defaut"]
    morceau = paragraphe.add_run(texte)
    morceau.italic = True
    morceau.font.size = Pt(PARAMETRES["en_tete_taille_pt"])
    morceau.font.color.rgb = RGBColor.from_string(_eclaircir(couleur_texte, PARAMETRES["en_tete_part_blanc"]))
    if langages_documents.reglages(theme.get("langage"))["en_tete"] == "aucun":
        return
    _bordure_paragraphe(
        paragraphe._p.get_or_add_pPr(), "bottom", PARAMETRES["en_tete_trait"],
        _eclaircir(theme.get("couleur_accent") or couleur_texte, PARAMETRES["tableau_part_blanc_trait"]), 4,
    )


def _declarer_langue(document, langue: str) -> None:
    """Langue du texte (correcteur orthographique de Word) : w:lang dans les valeurs par défaut du fichier."""
    code = PARAMETRES["codes_langue_word"].get(langue) or PARAMETRES["codes_langue_word"][PARAMETRES["langue_defaut"]]
    for propriete in document.styles.element.xpath("./w:docDefaults/w:rPrDefault/w:rPr"):
        for ancien in propriete.findall(qn("w:lang")):
            propriete.remove(ancien)
        balise = OxmlElement("w:lang")
        balise.set(qn("w:val"), code)
        balise.set(qn("w:eastAsia"), code)
        propriete.append(balise)


def _mise_en_page_valide(orientation="", marges_cm=0, taille_police_pt=0, interligne=0) -> dict:
    """Mise en page demandée, ramenée à des valeurs raisonnables (une valeur absente ou absurde est ignorée)."""
    def nombre(valeur, minimum, maximum, defaut):
        try:
            valeur = float(valeur)
        except (TypeError, ValueError):
            return defaut
        return valeur if minimum <= valeur <= maximum else defaut

    paysage = str(orientation or "").strip().lower() in ("paysage", "landscape")
    marge = nombre(marges_cm, PARAMETRES["marge_min_cm"], PARAMETRES["marge_max_cm"], PARAMETRES["marge_cm"])
    largeur_mm = PARAMETRES["hauteur_page_mm"] if paysage else PARAMETRES["largeur_page_mm"]
    return {
        "orientation": "paysage" if paysage else "portrait",
        "marge_cm": marge,
        "taille_police_pt": nombre(
            taille_police_pt, PARAMETRES["taille_min_pt"], PARAMETRES["taille_max_pt"], PARAMETRES["taille_police_pt"]
        ),
        "interligne": nombre(interligne, PARAMETRES["interligne_min"], PARAMETRES["interligne_max"], PARAMETRES["interligne"]),
        "largeur_utile_cm": largeur_mm / 10 - 2 * marge,
    }


def _appliquer_orientation(section, mise_en_page: dict) -> None:
    largeur, hauteur = Mm(PARAMETRES["largeur_page_mm"]), Mm(PARAMETRES["hauteur_page_mm"])
    if mise_en_page["orientation"] == "paysage":
        section.orientation = WD_ORIENT.LANDSCAPE
        largeur, hauteur = hauteur, largeur
    section.page_width, section.page_height = largeur, hauteur
    for cote in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, cote, Cm(mise_en_page["marge_cm"]))


def _mise_en_page_courante() -> dict:
    rendu = _RENDU.get()
    return rendu["mise_en_page"] if rendu and rendu.get("mise_en_page") else _mise_en_page_valide()


_SUIVANTS_COLONNES = (
    "formProt", "vAlign", "noEndnote", "titlePg", "textDirection", "bidi", "rtlGutter", "docGrid",
    "printerSettings", "sectPrChange",
)


def _definir_colonnes(section, nombre: int) -> None:
    """Nombre de colonnes de la section (une seule colonne : le texte reprend sur toute la largeur)."""
    proprietes = section._sectPr
    for ancien in proprietes.findall(qn("w:cols")):
        proprietes.remove(ancien)
    colonnes = OxmlElement("w:cols")
    colonnes.set(qn("w:num"), str(nombre))
    colonnes.set(qn("w:space"), str(int(Cm(PARAMETRES["colonnes_espace_cm"]).twips)))
    suivant = next((e for e in proprietes if e.tag in {qn(f"w:{n}") for n in _SUIVANTS_COLONNES}), None)
    if suivant is None:
        proprietes.append(colonnes)
    else:
        suivant.addprevious(colonnes)


def _paragraphe_invisible(paragraphe) -> None:
    """Paragraphe qui ne prend aucune place visible (il ne sert qu'à porter un saut de section ou de colonne)."""
    paragraphe.paragraph_format.space_before = Pt(0)
    paragraphe.paragraph_format.space_after = Pt(0)
    paragraphe.paragraph_format.line_spacing = Pt(1)
    for morceau in paragraphe.runs:
        morceau.font.size = Pt(1)


def _saut_de_section(document, nombre: int) -> None:
    """Saut de section continu : le texte qui suit s'écrit sur `nombre` colonnes (1 : toute la largeur)."""
    section = document.add_section(WD_SECTION.CONTINUOUS)
    _definir_colonnes(section, nombre)
    # La première page différente (page de garde sans en-tête) ne vaut que pour la première section.
    for premiere_page in section._sectPr.findall(qn("w:titlePg")):
        section._sectPr.remove(premiere_page)
    rendu = _RENDU.get()
    if rendu is not None:
        rendu["colonnes"] = nombre
    _paragraphe_invisible(document.paragraphs[-1])


def _ouvrir_colonnes(document, nombre: int) -> None:
    _saut_de_section(document, nombre)


def _fermer_colonnes(document) -> None:
    _saut_de_section(document, 1)


def _changer_de_colonne(document) -> None:
    paragraphe = document.add_paragraph()
    paragraphe.add_run().add_break(WD_BREAK.COLUMN)
    _paragraphe_invisible(paragraphe)


def _style_encadre(nom: str, argument: str, theme: dict) -> dict:
    """Fond et barre d'un encadré : nom prédéfini, couleur hexadécimale donnée, ou couleur d'accent du document."""
    nom = PARAMETRES["noms_encadres"].get(nom.lower(), "encadre")
    choisie = couleur_valide(argument or "")
    predefini = PARAMETRES["encadres"].get(nom)
    if choisie:
        fond, barre = _eclaircir(choisie, PARAMETRES["encadre_part_blanc_fond_perso"]), choisie
    elif predefini:
        fond, barre = predefini
    else:
        fond, barre = _eclaircir(theme["couleur_accent"], PARAMETRES["encadre_part_blanc_fond"]), theme["couleur_accent"]
    return {"fond": fond, "barre": barre, "texte_blanc": False}


def _style_bandeau(theme: dict) -> dict:
    return {"fond": theme["couleurs_titres"][0], "barre": None, "texte_blanc": True}


def _habiller_paragraphe_encadre(paragraphe, encadre: dict) -> None:
    """Fond coloré (et barre à gauche) sur un paragraphe appartenant à un encadré."""
    proprietes = paragraphe._p.get_or_add_pPr()
    if encadre["barre"]:
        _bordure_paragraphe(proprietes, "left", PARAMETRES["encadre_trait"], encadre["barre"], 8)
        if paragraphe.paragraph_format.left_indent is None:
            paragraphe.paragraph_format.left_indent = Cm(PARAMETRES["encadre_retrait_cm"])
    _fond_paragraphe(proprietes, encadre["fond"])
    if encadre["texte_blanc"]:
        for morceau in paragraphe.runs:
            morceau.font.color.rgb = RGBColor.from_string("FFFFFF")


def _preparer_document(theme: dict = None, mise_en_page: dict = None):
    document = docx_lib.Document()
    mise_en_page = mise_en_page or _mise_en_page_courante()
    section = document.sections[0]
    _appliquer_orientation(section, mise_en_page)
    normal = document.styles["Normal"]
    normal.font.name = PARAMETRES["police"]
    normal.font.size = Pt(mise_en_page["taille_police_pt"])
    normal.paragraph_format.space_after = Pt(PARAMETRES["espace_apres_pt"])
    theme = theme or _theme_courant()
    _appliquer_theme(document, {**theme, "taille_police_pt": mise_en_page["taille_police_pt"]})
    _habiller_styles(document, theme)
    _habiller_langage(document, theme)
    document.styles["Normal"].paragraph_format.line_spacing = mise_en_page["interligne"]
    _definir_puces(document)
    rendu = _RENDU.get()
    _declarer_langue(document, rendu["langue"] if rendu else PARAMETRES["langue_defaut"])
    _ajouter_numeros_de_page(section)
    return document


def construire_document_word(
    titre: str,
    contenu_markdown: str,
    couleurs: dict = None,
    police: str = "",
    police_titres: str = "",
    page_de_garde: bool = False,
    sous_titre: str = "",
    auteur: str = "",
    date: str = "",
    sommaire: bool = False,
    langue: str = "",
    document_existant: bytes = None,
    avertissements: list = None,
    orientation: str = "",
    marges_cm=0,
    taille_police_pt=0,
    interligne=0,
    en_tete: str = "",
    exigences=None,
    filigrane: str = "",
    langage: str = "",
) -> bytes:
    """Construit le .docx et le renvoie sous forme d'octets.

    Si `document_existant` (octets d'un .docx produit plus tôt par cette fonction) est donné, le contenu est
    ajouté à sa suite : thème, langue, page de garde et sommaire d'origine sont gardés (le sommaire est
    reconstruit avec les nouveaux titres) et les options de mise en forme passées ici sont ignorées.
    `couleurs` : {"principale", "accent", "texte"} en hexadécimal, choisies par l'IA selon le contenu.
    `avertissements`, si c'est une liste, reçoit les problèmes non bloquants (image introuvable, couleur invalide).
    `orientation` ("portrait" ou "paysage"), `marges_cm`, `taille_police_pt` et `interligne` règlent la page ; une
    valeur absente ou absurde est ignorée, et la suite d'un document garde la mise en page du début.
    `en_tete` : texte écrit en haut de chaque page (hors page de garde). `exigences` : ce que la personne a demandé
    et que le serveur vérifie à la fin (voir core/conformite_documents.py) ; les deux sont gardés dans les
    propriétés du fichier pour la suite d'un document écrit en plusieurs appels.
    `filigrane` : mot posé en diagonale derrière le texte de toutes les pages (« Brouillon »...), au premier appel
    seulement : la suite d'un document garde celui du début.
    Notes de bas de page : `[^nom]` dans le texte et `[^nom]: texte de la note` sur sa propre ligne.
    """
    if document_existant is not None:
        document = docx_lib.Document(io.BytesIO(document_existant))
        options = _lire_options(document)
        langue = _langue_valide(options["langue"])
        theme_resolu = _resoudre_theme(options, options["police"], options["titres"], titre, options["langage"])
        mise_en_page = _mise_en_page_valide(
            options["orientation"], options["marge"], options["taille"], options["interligne"]
        )
    else:
        langue = _langue_valide(langue)
        # Un nouveau document a toujours un langage visuel : celui demandé, sinon un tiré du titre.
        theme_resolu = _resoudre_theme(
            couleurs, police, police_titres, titre,
            langages_documents.nom_valide(langage) or langages_documents.choisir_automatiquement(titre),
        )
        mise_en_page = _mise_en_page_valide(orientation, marges_cm, taille_police_pt, interligne)
    rendu = {
        "theme": theme_resolu, "langue": langue, "images": 0, "debut": time.monotonic(), "avertissements": [],
        "mise_en_page": mise_en_page, "colonnes": 1,
    }
    _RENDU.set(rendu)
    if document_existant is None:
        for nom, valeur in (couleurs or {}).items() if isinstance(couleurs, dict) else ():
            if valeur and not couleur_valide(valeur):
                _avertir(f"couleur « {nom} » ignorée ({valeur}) : il faut six chiffres hexadécimaux, par exemple 0B5C7A.")
        document = _preparer_document(theme_resolu, mise_en_page)
        _memoriser_options(document, theme_resolu, langue, mise_en_page, en_tete, exigences)
        garde_ecrite = False
        if page_de_garde:
            garde_ecrite = _ajouter_page_de_garde(document, titre, sous_titre, auteur, date, theme_resolu)
        elif titre:
            document.add_heading(str(titre), level=0)
        _ajouter_en_tete(document, en_tete, theme_resolu, garde_ecrite)
        # Après l'en-tête courant : la page de garde a alors son propre en-tête, le filigrane doit y être aussi.
        if str(filigrane or "").strip():
            reglages_filigrane = {**PARAMETRES["filigrane"], "police": theme_resolu["police"]}
            if filigrane_valide(filigrane, reglages_filigrane["longueur_max"]) != " ".join(str(filigrane).split()):
                _avertir(f"filigrane coupé à {reglages_filigrane['longueur_max']} caractères.")
            ajouter_filigrane(document, filigrane, reglages_filigrane)
        if sommaire:
            _ajouter_emplacement_sommaire(document)

    texte_normalise, textes_notes, avertissements_notes = extraire_notes(
        normaliser_markdown(contenu_markdown, "word", notes_vraies=True)
    )
    for message in avertissements_notes:
        _avertir(message)
    notes = None
    if textes_notes:
        taille_notes = taille_note(
            mise_en_page["taille_police_pt"], PARAMETRES["note_part_taille"], PARAMETRES["note_taille_min_pt"]
        )
        notes = NotesBasDePage(document, taille_notes)
    rendu["notes"] = notes
    rendu["textes_notes"] = textes_notes
    lignes = texte_normalise.split("\n")
    numeros_en_cours: dict = {}
    encadre_courant = None
    pile_blocs: list = []
    pile_indentation: list = []
    dernier_etait_tableau = False
    alignement_courant = None
    i = 0
    while i < len(lignes):
        ligne = lignes[i]
        if not ligne.strip():
            i += 1
            continue

        est_puce = None if _RE_SEPARATEUR.match(ligne) else _RE_PUCE.match(ligne)
        est_numero = _RE_NUMERO.match(ligne)
        if not (est_puce or est_numero):
            numeros_en_cours.clear()
            pile_indentation.clear()

        espacer = dernier_etait_tableau
        if _RE_SAUT_PAGE.match(ligne):
            document.add_page_break()
            dernier_etait_tableau = False
            i += 1
            continue
        if _RE_FIN_ALIGNEMENT.match(ligne):
            if pile_blocs:
                genre, avant = pile_blocs.pop()
                if genre == "alignement":
                    alignement_courant = avant
                elif genre == "encadre":
                    encadre_courant = avant
                else:
                    _fermer_colonnes(document)
            i += 1
            continue
        if pile_blocs and pile_blocs[-1][0] == "colonnes" and _RE_SEPARATEUR_COLONNE.match(ligne):
            _changer_de_colonne(document)
            i += 1
            continue
        balise_alignement = _RE_ALIGNEMENT.match(ligne)
        directive = None if balise_alignement else _RE_DIRECTIVE.match(ligne)
        if balise_alignement:
            pile_blocs.append(("alignement", alignement_courant))
            alignement_courant = _ALIGNEMENTS[balise_alignement.group(1).lower()]
            i += 1
            continue
        if directive:
            nom_directive = directive.group("nom").lower()
            if nom_directive in PARAMETRES["noms_colonnes"]:
                nombre = re.search(r"\d", directive.group("argument") or "")
                _ouvrir_colonnes(document, min(max(int(nombre.group(0)) if nombre else 2, 2), PARAMETRES["colonnes_max"]))
                pile_blocs.append(("colonnes", None))
                i += 1
                continue
            if nom_directive in PARAMETRES["noms_bandeau"] or nom_directive in PARAMETRES["noms_encadres"]:
                pile_blocs.append(("encadre", encadre_courant))
                if nom_directive in PARAMETRES["noms_bandeau"]:
                    encadre_courant = _style_bandeau(theme_resolu)
                else:
                    encadre_courant = _style_encadre(nom_directive, directive.group("argument"), theme_resolu)
                i += 1
                continue
        formule_affichee = _lire_formule_affichee(lignes, i)
        if formule_affichee:
            paragraphes_formule = _ajouter_formule_affichee(document, formule_affichee[0])
            if encadre_courant:
                for paragraphe_formule in paragraphes_formule:
                    _habiller_paragraphe_encadre(paragraphe_formule, encadre_courant)
            if espacer:
                paragraphes_formule[0].paragraph_format.space_before = Pt(PARAMETRES["espace_apres_tableau_pt"])
            dernier_etait_tableau = False
            i = formule_affichee[1]
            continue
        image_trouvee = _RE_IMAGE.match(ligne)
        if image_trouvee:
            _ajouter_image(document, image_trouvee.group("alt").strip(), image_trouvee.group("url"))
            if encadre_courant:
                _habiller_paragraphe_encadre(document.paragraphs[-1], encadre_courant)
            if espacer:
                document.paragraphs[-1].paragraph_format.space_before = Pt(PARAMETRES["espace_apres_tableau_pt"])
            dernier_etait_tableau = False
            i += 1
            continue
        if _RE_CODE.match(ligne):
            i += 1
            while i < len(lignes) and not _RE_CODE.match(lignes[i]):
                paragraphe = document.add_paragraph()
                paragraphe.paragraph_format.space_after = Pt(0)
                paragraphe.paragraph_format.left_indent = Cm(PARAMETRES["retrait_code_cm"])
                if espacer:
                    paragraphe.paragraph_format.space_before = Pt(PARAMETRES["espace_apres_tableau_pt"])
                    espacer = False
                morceau = paragraphe.add_run(lignes[i])
                morceau.font.name = PARAMETRES["police_code"]
                morceau.font.size = Pt(PARAMETRES["taille_code_pt"])
                paragraphe.paragraph_format.line_spacing = 1.0
                proprietes = paragraphe._p.get_or_add_pPr()
                _bordure_paragraphe(
                    proprietes, "left", PARAMETRES["code_trait"], _theme_courant()["couleur_trait_tableau"], 8
                )
                _fond_paragraphe(proprietes, PARAMETRES["fond_code"])
                i += 1
            i += 1
            dernier_etait_tableau = False
            continue

        if _RE_LIGNE_TABLEAU.match(ligne):
            bloc = []
            while i < len(lignes) and _RE_LIGNE_TABLEAU.match(lignes[i]):
                bloc.append(lignes[i])
                i += 1
            if dernier_etait_tableau:
                document.add_paragraph()
            _ajouter_tableau(document, bloc)
            dernier_etait_tableau = True
            continue
        dernier_etait_tableau = False

        titre_trouve = _RE_TITRE.match(ligne)
        if titre_trouve:
            niveau = min(len(titre_trouve.group(1)), PARAMETRES["niveau_titre_max"])
            _ajouter_texte(document.add_heading("", level=niveau), titre_trouve.group(2).strip())
        elif _RE_SEPARATEUR.match(ligne):
            _ajouter_separateur(document)
        elif est_puce:
            niveau = _niveau_liste(est_puce.group(1), pile_indentation)
            paragraphe = document.add_paragraph(style=_STYLE_PUCE[niveau])
            _ajouter_texte(paragraphe, est_puce.group(2))
        elif est_numero:
            niveau = _niveau_liste(est_numero.group(1), pile_indentation)
            for plus_profond in [n for n in numeros_en_cours if n > niveau]:
                del numeros_en_cours[plus_profond]
            if niveau not in numeros_en_cours:
                numeros_en_cours[niveau] = _nouvelle_numerotation(document, _STYLE_NUMERO[niveau])
            paragraphe = document.add_paragraph(style=_STYLE_NUMERO[niveau])
            _appliquer_numerotation(paragraphe, numeros_en_cours[niveau])
            _ajouter_texte(paragraphe, est_numero.group(2))
        elif _RE_CITATION.match(ligne):
            paragraphe = document.add_paragraph(style="Quote")
            _ajouter_texte(paragraphe, _RE_CITATION.match(ligne).group(1).strip())
        else:
            paragraphe = document.add_paragraph()
            _ajouter_texte(paragraphe, ligne.strip())
        if alignement_courant is not None and document.paragraphs:
            document.paragraphs[-1].alignment = alignement_courant
        if encadre_courant and document.paragraphs:
            _habiller_paragraphe_encadre(document.paragraphs[-1], encadre_courant)
        if espacer and document.paragraphs:
            dernier = document.paragraphs[-1].paragraph_format
            if dernier.space_before is None:
                dernier.space_before = Pt(PARAMETRES["espace_apres_tableau_pt"])
        i += 1

    while pile_blocs:
        if pile_blocs.pop()[0] == "colonnes":
            _fermer_colonnes(document)
    _finaliser_sommaire(document, theme_resolu)
    if notes is not None:
        notes.finaliser()
    if avertissements is not None:
        avertissements.extend(rendu["avertissements"])
    flux = io.BytesIO()
    document.save(flux)
    _RENDU.set(None)
    return flux.getvalue()
