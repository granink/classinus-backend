"""
Analyse des modeles fournis par l'utilisateur (Word, PowerPoint, Excel), etape 2 de « Mes modeles ».

Role : verifier qu'un fichier est un vrai modele exploitable, et dire ce que Classinus en a compris
(polices, couleurs, styles, mises en page...) pour l'afficher a la personne avant toute generation.

Aucune ecriture : ce module ne fait que lire. Il ne leve que ErreurModeleUtilisateur, dont le `code` est un
code d'erreur API stable (core/erreurs.py), jamais une exception technique brute.
"""
import io
import logging
import re
import zipfile
from xml.etree import ElementTree as ET

VERSION_ANALYSE = 1

FORMATS = {
    "word": (".docx", ".dotx"),
    "powerpoint": (".pptx", ".potx"),
    "excel": (".xlsx", ".xltx"),
}

# Partie principale propre a chaque format : preuve qu'on a bien un fichier Office de ce format.
_PARTIE_PRINCIPALE = {
    "word": "word/document.xml",
    "powerpoint": "ppt/presentation.xml",
    "excel": "xl/workbook.xml",
}

# Garde contre les archives piegees : taille totale depliee et rapport de compression.
TAILLE_DEPLIEE_MAX = 600 * 1024 * 1024
RAPPORT_COMPRESSION_MAX = 200
NB_PARTIES_MAX = 20000

# Limites d'affichage de l'analyse (pas des limites de fichier).
MAX_STYLES = 40
MAX_FEUILLES = 30
MAX_COLONNES = 60
MAX_MISES_EN_PAGE = 60

_NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
}
_TYPES_MODELE_VERS_DOCUMENT = (
    ("wordprocessingml.template.main+xml", "wordprocessingml.document.main+xml"),
    ("spreadsheetml.template.main+xml", "spreadsheetml.sheet.main+xml"),
)


class ErreurModeleUtilisateur(Exception):
    """Le fichier ne peut pas servir de modele. `code` est un code d'erreur API (core/erreurs.py)."""

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params


def extension_de(nom_fichier: str) -> str:
    nom = (nom_fichier or "").strip().lower()
    return nom[nom.rfind("."):] if "." in nom else ""


def format_depuis_nom(nom_fichier: str):
    """'word', 'powerpoint', 'excel', ou None si l'extension n'est pas celle d'un modele pris en charge."""
    extension = extension_de(nom_fichier)
    for nom_format, extensions in FORMATS.items():
        if extension in extensions:
            return nom_format
    return None


def verifier_archive(octets: bytes, format_attendu: str) -> zipfile.ZipFile:
    """Ouvre l'archive Office et verifie qu'elle est saine et du bon format. ErreurModeleUtilisateur sinon."""
    if not octets:
        raise ErreurModeleUtilisateur("FICHIER_VIDE")
    try:
        archive = zipfile.ZipFile(io.BytesIO(octets))
        parties = archive.infolist()
    except (zipfile.BadZipFile, OSError, ValueError):
        raise ErreurModeleUtilisateur("MODELE_FICHIER_ILLISIBLE")
    if len(parties) > NB_PARTIES_MAX:
        raise ErreurModeleUtilisateur("MODELE_FICHIER_ILLISIBLE")
    total = sum(p.file_size for p in parties)
    compresse = max(1, sum(p.compress_size for p in parties))
    if total > TAILLE_DEPLIEE_MAX or total / compresse > RAPPORT_COMPRESSION_MAX:
        raise ErreurModeleUtilisateur("MODELE_FICHIER_SUSPECT")
    noms = {p.filename for p in parties}
    if "[Content_Types].xml" not in noms:
        raise ErreurModeleUtilisateur("MODELE_FICHIER_ILLISIBLE")
    if _PARTIE_PRINCIPALE[format_attendu] not in noms:
        autre = next((f for f, partie in _PARTIE_PRINCIPALE.items() if partie in noms), None)
        if autre:
            raise ErreurModeleUtilisateur("MODELE_FORMAT_INCOHERENT", attendu=format_attendu, trouve=autre)
        raise ErreurModeleUtilisateur("MODELE_FICHIER_ILLISIBLE")
    return archive


def _en_document(octets: bytes) -> bytes:
    """python-docx et openpyxl refusent le type .dotx / .xltx : on le remplace par celui du document, en memoire seulement."""
    try:
        archive = zipfile.ZipFile(io.BytesIO(octets))
        contenu = archive.read("[Content_Types].xml").decode("utf-8")
    except (zipfile.BadZipFile, KeyError, UnicodeDecodeError):
        return octets
    corrige = contenu
    for ancien, nouveau in _TYPES_MODELE_VERS_DOCUMENT:
        corrige = corrige.replace(ancien, nouveau)
    if corrige == contenu:
        return octets
    sortie = io.BytesIO()
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as ecrit:
        for partie in archive.infolist():
            donnees = corrige.encode("utf-8") if partie.filename == "[Content_Types].xml" else archive.read(partie.filename)
            ecrit.writestr(partie, donnees)
    return sortie.getvalue()


def _hexa(valeur):
    texte = str(valeur or "").strip().lstrip("#").upper()
    return texte if re.fullmatch(r"[0-9A-F]{6}", texte) else None


def _theme(archive: zipfile.ZipFile) -> dict:
    """Polices et couleurs du theme Office du fichier : {'polices': {'titres', 'corps'}, 'couleurs': {nom: hexa}}."""
    chemin = next((n for n in archive.namelist() if re.fullmatch(r"(word|ppt|xl)/theme/theme\d*\.xml", n)), None)
    resultat = {"polices": {"titres": "", "corps": ""}, "couleurs": {}}
    if not chemin:
        return resultat
    try:
        racine = ET.fromstring(archive.read(chemin))
    except (ET.ParseError, KeyError):
        return resultat
    schema = racine.find(".//a:clrScheme", _NS)
    if schema is not None:
        for element in schema:
            nom = element.tag.rsplit("}", 1)[-1]
            for enfant in element:
                valeur = enfant.get("val") if enfant.tag.endswith("srgbClr") else enfant.get("lastClr")
                if _hexa(valeur):
                    resultat["couleurs"][nom] = _hexa(valeur)
    for cle, balise in (("titres", "majorFont"), ("corps", "minorFont")):
        latin = racine.find(f".//a:{balise}/a:latin", _NS)
        nom = (latin.get("typeface") if latin is not None else "") or ""
        resultat["polices"][cle] = "" if nom.startswith("+") else nom
    return resultat


def _cm(valeur) -> float | None:
    try:
        return round(float(valeur) / 360000, 2)
    except (TypeError, ValueError):
        return None


def _avertissement(code: str, **params) -> dict:
    return {"code": code, "params": params}


# === Word ===

def _analyser_word(octets: bytes, archive: zipfile.ZipFile) -> dict:
    import docx
    from docx.enum.style import WD_STYLE_TYPE

    try:
        document = docx.Document(io.BytesIO(_en_document(octets)))
    except Exception as erreur:
        logging.warning("Modele Word illisible : %s", type(erreur).__name__)
        raise ErreurModeleUtilisateur("MODELE_FICHIER_ILLISIBLE")
    theme = _theme(archive)
    avertissements = []

    styles = []
    prefixes = ("heading", "title", "subtitle", "normal", "titre", "sous-titre")
    for style in document.styles:
        try:
            if style.type != WD_STYLE_TYPE.PARAGRAPH:
                continue
            if style.builtin and not style.name.lower().startswith(prefixes):
                continue
            couleur = None
            if style.font.color is not None and style.font.color.type is not None:
                couleur = _hexa(style.font.color.rgb)
            styles.append({
                "nom": style.name, "personnalise": not style.builtin, "police": style.font.name or "",
                "taille_pt": style.font.size.pt if style.font.size else None, "couleur": couleur,
                "gras": bool(style.font.bold), "italique": bool(style.font.italic),
            })
        except Exception:
            continue
        if len(styles) >= MAX_STYLES:
            break
    if not any(s["nom"].lower().startswith(("heading", "titre")) for s in styles):
        avertissements.append(_avertissement("MODELE_WORD_SANS_STYLES_TITRES"))

    section = document.sections[0] if document.sections else None
    page = None
    if section is not None:
        page = {
            "largeur_cm": _cm(section.page_width), "hauteur_cm": _cm(section.page_height),
            "marges_cm": {c: _cm(getattr(section, f"{c}_margin")) for c in ("top", "bottom", "left", "right")},
            "orientation": "paysage" if (section.page_width or 0) > (section.page_height or 0) else "portrait",
        }

    def _bloc(entete_ou_pied) -> dict:
        try:
            texte = " ".join(p.text.strip() for p in entete_ou_pied.paragraphs if p.text.strip())
            xml = entete_ou_pied._element.xml
        except Exception:
            return {"texte": "", "images": 0, "numero_page": False}
        return {
            "texte": texte[:200], "images": xml.count("<w:drawing") + xml.count("<w:pict"),
            "numero_page": "PAGE" in xml and ("w:fldChar" in xml or "w:fldSimple" in xml),
        }

    en_tete = _bloc(section.header) if section is not None else {"texte": "", "images": 0, "numero_page": False}
    pied = _bloc(section.footer) if section is not None else {"texte": "", "images": 0, "numero_page": False}
    premiere_page_distincte = bool(section is not None and section.different_first_page_header_footer)
    corps = document.element.body.xml
    return {
        "polices": theme["polices"], "couleurs": theme["couleurs"], "styles": styles, "page": page,
        "nb_sections": len(document.sections), "en_tete": en_tete, "pied": pied,
        "page_de_garde": premiere_page_distincte, "logo": bool(en_tete["images"] or pied["images"]),
        "colonnes": max([int(m) for m in re.findall(r'<w:cols [^>]*w:num="(\d+)"', corps)] or [1]),
        "avertissements": avertissements,
    }


# === PowerPoint ===

def _analyser_powerpoint(octets: bytes, archive: zipfile.ZipFile) -> dict:
    from core import theme_pptx

    try:
        presentation = theme_pptx.ouvrir_modele(octets)
    except theme_pptx.ErreurModele:
        raise ErreurModeleUtilisateur("MODELE_POWERPOINT_SANS_TITRE")
    theme = _theme(archive)
    mises_en_page = []
    for rang, mise in enumerate(presentation.slide_layouts):
        if rang >= MAX_MISES_EN_PAGE:
            break
        zones = []
        for forme in mise.placeholders:
            try:
                zones.append(str(forme.placeholder_format.type).split(".")[-1].split(" ")[0].lower())
            except Exception:
                continue
        mises_en_page.append({"nom": mise.name, "zones": zones, "avec_titre": any(z in ("title", "center_title") for z in zones)})
    avertissements = []
    if not theme["couleurs"]:
        avertissements.append(_avertissement("MODELE_THEME_SANS_COULEURS"))
    nb_diapositives = len([n for n in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)])
    return {
        "polices": theme["polices"], "couleurs": theme["couleurs"], "mises_en_page": mises_en_page,
        "nb_masques": len(presentation.slide_masters), "nb_diapositives_modele": nb_diapositives,
        "format_diapositive": {"largeur_cm": _cm(presentation.slide_width), "hauteur_cm": _cm(presentation.slide_height)},
        "avertissements": avertissements,
    }


# === Excel ===

def _couleur_cellule(couleur):
    """Hexadecimal d'une couleur openpyxl, ou None si elle vient du theme ou n'est pas definie."""
    try:
        return _hexa(couleur.rgb[-6:]) if couleur is not None and couleur.type == "rgb" and isinstance(couleur.rgb, str) else None
    except Exception:
        return None


def _analyser_excel(octets: bytes, archive: zipfile.ZipFile) -> dict:
    import openpyxl

    try:
        classeur = openpyxl.load_workbook(io.BytesIO(_en_document(octets)), data_only=False)
    except Exception as erreur:
        logging.warning("Modele Excel illisible : %s", type(erreur).__name__)
        raise ErreurModeleUtilisateur("MODELE_FICHIER_ILLISIBLE")
    theme = _theme(archive)
    feuilles = []
    for feuille in classeur.worksheets[:MAX_FEUILLES]:
        entetes = []
        formats = []
        for colonne in range(1, min(feuille.max_column or 0, MAX_COLONNES) + 1):
            tete = feuille.cell(row=1, column=colonne)
            valeur = feuille.cell(row=2, column=colonne)
            if colonne <= 12:
                entetes.append({
                    "texte": str(tete.value)[:60] if tete.value is not None else "",
                    "fond": _couleur_cellule(tete.fill.fgColor) if tete.fill and tete.fill.fill_type else None,
                    "police": tete.font.name if tete.font else None, "gras": bool(tete.font and tete.font.bold),
                })
            if valeur.number_format and valeur.number_format != "General" and valeur.number_format not in formats:
                formats.append(valeur.number_format)
        feuilles.append({
            "nom": feuille.title, "lignes": feuille.max_row, "colonnes": feuille.max_column,
            "volet_fige": bool(feuille.freeze_panes), "filtre_auto": bool(feuille.auto_filter and feuille.auto_filter.ref),
            "tableaux": len(feuille.tables), "fusions": len(feuille.merged_cells.ranges),
            "graphiques": len(getattr(feuille, "_charts", [])), "entetes": entetes, "formats_nombres": formats[:8],
            "mise_en_forme_conditionnelle": bool(feuille.conditional_formatting),
            "listes_deroulantes": bool(feuille.data_validations and feuille.data_validations.dataValidation),
        })
    avertissements = []
    if len(classeur.worksheets) > MAX_FEUILLES:
        avertissements.append(_avertissement("MODELE_EXCEL_FEUILLES_TRONQUEES", max=MAX_FEUILLES))
    return {
        "polices": theme["polices"], "couleurs": theme["couleurs"], "feuilles": feuilles,
        "noms_definis": list(classeur.defined_names.keys())[:30] if hasattr(classeur.defined_names, "keys") else [],
        "nb_feuilles": len(classeur.worksheets), "avertissements": avertissements,
    }


_ANALYSEURS = {"word": _analyser_word, "powerpoint": _analyser_powerpoint, "excel": _analyser_excel}


def analyser(format_modele: str, octets: bytes) -> dict:
    """Verifie le fichier puis renvoie son analyse (JSON simple, version VERSION_ANALYSE). ErreurModeleUtilisateur si inutilisable."""
    if format_modele not in _ANALYSEURS:
        raise ErreurModeleUtilisateur("MODELE_FORMAT_NON_SUPPORTE")
    archive = verifier_archive(octets, format_modele)
    try:
        resultat = _ANALYSEURS[format_modele](octets, archive)
    except ErreurModeleUtilisateur:
        raise
    except Exception as erreur:
        logging.exception("Analyse du modele %s en echec : %s", format_modele, type(erreur).__name__)
        raise ErreurModeleUtilisateur("MODELE_ANALYSE_ECHEC")
    resultat["version"] = VERSION_ANALYSE
    resultat["format"] = format_modele
    return resultat
