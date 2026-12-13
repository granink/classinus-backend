"""
Classeurs Excel (.xlsx) complets (13/12/2026) : plusieurs feuilles, formules vivantes, formats de nombres
et de dates, largeurs ajustées, en-têtes colorés, lignes de totaux et graphiques.

Après construction, LibreOffice recalcule une copie du classeur (core/recalcul_excel.py) : les formules en
erreur sont signalées au modèle pour qu'il les corrige, et les valeurs calculées lui sont rendues. Le fichier
livré reste celui d'openpyxl.
"""

import datetime
import io
import re

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

PARAMETRES = {
    "feuilles_max": 20,
    "lignes_max": 50000,
    "colonnes_max": 200,
    "largeur_min": 10,
    "largeur_max": 60,
    "graphiques_max": 8,
}

FORMATS = {
    "entier": "#,##0",
    "nombre": "#,##0.00",
    "montant": "#,##0.00",
    "pourcentage": "0.0%",
    "date": "DD/MM/YYYY",
    "texte": "@",
}

TOTAUX = {"somme": "SUM", "moyenne": "AVERAGE", "min": "MIN", "max": "MAX", "nombre": "COUNTA"}

# Formules qui iraient lire un fichier du serveur ou appeler une adresse pendant le recalcul, ou chez la
# personne à l'ouverture : écrites comme du texte.
_FORMULE_INTERDITE = re.compile(r"WEBSERVICE|FILTERXML|\bDDE\b|DDE\(|\bRTD\(|file:|\||\[|#\$", re.IGNORECASE)
_ADRESSE_HORS_LIEN = re.compile(r"://")
_DATE_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _couleur(valeur, repli: str) -> str:
    texte = str(valeur or "").strip().lstrip("#")
    return texte.upper() if re.fullmatch(r"[0-9a-fA-F]{6}", texte) else repli


def _texte_sur(fond: str) -> str:
    r, v, b = (int(fond[i : i + 2], 16) for i in (0, 2, 4))
    return "000000" if (0.299 * r + 0.587 * v + 0.114 * b) > 150 else "FFFFFF"


def _nom_unique(nom: str, pris: set) -> str:
    base = "".join(c for c in str(nom or "") if c not in ':\\/?*[]').strip("'").strip()[:31] or str(len(pris) + 1)
    candidat, n = base, 2
    while candidat.lower() in pris:
        suffixe = f" {n}"
        candidat = base[: 31 - len(suffixe)] + suffixe
        n += 1
    pris.add(candidat.lower())
    return candidat


def _ecrire(cellule, valeur, avertissements: list):
    if isinstance(valeur, (dict, list, tuple, set)):
        valeur = str(valeur)
    if isinstance(valeur, str):
        if valeur.startswith("="):
            interdite = _FORMULE_INTERDITE.search(valeur) or (
                _ADRESSE_HORS_LIEN.search(valeur) and not valeur.upper().startswith("=HYPERLINK(")
            )
            cellule.value = valeur
            if interdite:
                cellule.data_type = "s"
                avertissements.append(
                    f"{cellule.parent.title}!{cellule.coordinate} : formule non autorisée, écrite comme du texte."
                )
            return
        if _DATE_ISO.match(valeur):
            try:
                cellule.value = datetime.date.fromisoformat(valeur)
                cellule.number_format = FORMATS["date"]
                return
            except ValueError:
                pass
        # Caractères de contrôle refusés par Excel.
        valeur = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", valeur)[:32767]
    cellule.value = valeur


def _colonne(reference, en_tetes: list):
    """Numéro de colonne (à partir de 1) désigné par un nom d'en-tête ou une lettre, sinon None."""
    texte = str(reference or "").strip()
    for i, nom in enumerate(en_tetes, start=1):
        if str(nom).strip().lower() == texte.lower():
            return i
    if re.fullmatch(r"[A-Z]{1,2}", texte):
        numero = 0
        for c in texte:
            numero = numero * 26 + ord(c) - 64
        return numero if numero <= len(en_tetes) else None
    return None


def _ajuster_largeurs(feuille) -> None:
    for i, colonne in enumerate(feuille.iter_cols(), start=1):
        longueur = 0
        for cellule in colonne:
            valeur = cellule.value
            if valeur is None:
                continue
            if isinstance(valeur, str) and valeur.startswith("="):
                longueur = max(longueur, 14)
            elif isinstance(valeur, (int, float)):
                longueur = max(longueur, len(f"{valeur:,.2f}"))
            else:
                longueur = max(longueur, max(len(l) for l in str(valeur).split("\n")))
        largeur = min(max(longueur + 3, PARAMETRES["largeur_min"]), PARAMETRES["largeur_max"])
        feuille.column_dimensions[get_column_letter(i)].width = largeur
        if longueur + 3 > PARAMETRES["largeur_max"]:
            for cellule in colonne:
                cellule.alignment = Alignment(wrap_text=True, vertical="top")


def _ajouter_graphiques(feuille, spec: dict, en_tetes: list, derniere_ligne: int, avertissements: list) -> None:
    ancre_colonne = get_column_letter(max(feuille.max_column, len(en_tetes)) + 2)
    for rang, graphique in enumerate((spec.get("graphiques") or [])[: PARAMETRES["graphiques_max"]]):
        genre = str(graphique.get("type") or "colonnes").lower()
        categories = _colonne(graphique.get("categories"), en_tetes)
        series = graphique.get("series") or []
        series = [series] if isinstance(series, str) else series
        colonnes = [c for c in (_colonne(s, en_tetes) for s in series) if c]
        if not categories or not colonnes or derniere_ligne < 2:
            avertissements.append(
                f"Feuille {feuille.title} : graphique ignoré, « categories » et « series » doivent nommer des en-têtes."
            )
            continue
        if genre == "camembert":
            objet, colonnes = PieChart(), colonnes[:1]
        elif genre == "ligne":
            objet = LineChart()
        else:
            objet = BarChart()
            objet.type = "bar" if genre == "barres" else "col"
        for c in colonnes:
            objet.add_data(Reference(feuille, min_col=c, min_row=1, max_row=derniere_ligne), titles_from_data=True)
        objet.set_categories(Reference(feuille, min_col=categories, min_row=2, max_row=derniere_ligne))
        objet.title = str(graphique.get("titre") or "") or None
        if genre != "camembert":
            objet.x_axis.title = str(graphique.get("titre_x") or "") or None
            objet.y_axis.title = str(graphique.get("titre_y") or "") or None
            # Sans ces deux lignes, les graduations n'apparaissent pas dans certaines versions d'Excel.
            objet.x_axis.delete = False
            objet.y_axis.delete = False
        objet.width, objet.height = 18, 9
        feuille.add_chart(objet, f"{ancre_colonne}{2 + rang * 19}")


def construire_classeur(titre: str, feuilles: list, couleurs: dict = None) -> tuple:
    """Renvoie (octets du .xlsx, liste d'avertissements). Lève ValueError si la demande est inexploitable."""
    if not isinstance(feuilles, list) or not feuilles:
        raise ValueError("« feuilles » doit être une liste d'au moins une feuille.")
    if len(feuilles) > PARAMETRES["feuilles_max"]:
        raise ValueError(f"{PARAMETRES['feuilles_max']} feuilles au maximum.")
    couleurs = couleurs if isinstance(couleurs, dict) else {}
    principale = _couleur(couleurs.get("principale"), "1F2937")
    accent = _couleur(couleurs.get("accent"), principale)
    texte = _couleur(couleurs.get("texte"), "000000")

    classeur = Workbook()
    classeur.remove(classeur.active)
    avertissements, noms = [], set()
    total_lignes = 0
    for rang, spec in enumerate(feuilles, start=1):
        if not isinstance(spec, dict):
            raise ValueError("Chaque feuille est un objet {nom, en_tetes, lignes}.")
        en_tetes = list(spec.get("en_tetes") or [])
        lignes = list(spec.get("lignes") or [])
        total_lignes += len(lignes)
        if total_lignes > PARAMETRES["lignes_max"] or len(en_tetes) > PARAMETRES["colonnes_max"]:
            raise ValueError("Classeur trop grand pour cet outil.")
        feuille = classeur.create_sheet(_nom_unique(spec.get("nom") or (titre if rang == 1 else f"{titre[:27]} {rang}"), noms))

        for c, nom in enumerate(en_tetes, start=1):
            cellule = feuille.cell(1, c)
            _ecrire(cellule, nom, avertissements)
            cellule.font = Font(bold=True, color=_texte_sur(principale))
            cellule.fill = PatternFill("solid", fgColor=principale)
            cellule.alignment = Alignment(vertical="center", wrap_text=True)
        for l, ligne in enumerate(lignes, start=2):
            valeurs = ligne if isinstance(ligne, (list, tuple)) else [ligne]
            for c, valeur in enumerate(valeurs[: PARAMETRES["colonnes_max"]], start=1):
                cellule = feuille.cell(l, c)
                _ecrire(cellule, valeur, avertissements)
                if texte != "000000":
                    cellule.font = Font(color=texte)
        derniere_ligne = len(lignes) + 1

        for reference, genre in (spec.get("formats") or {}).items():
            c = _colonne(reference, en_tetes)
            if not c:
                avertissements.append(f"Feuille {feuille.title} : format ignoré, colonne « {reference} » inconnue.")
                continue
            code = FORMATS.get(str(genre).lower(), str(genre))
            for l in range(2, derniere_ligne + 1):
                feuille.cell(l, c).number_format = code

        totaux = spec.get("totaux") or {}
        if totaux and lignes and en_tetes:
            ligne_total = derniere_ligne + 1
            for reference, genre in totaux.items():
                c = _colonne(reference, en_tetes)
                fonction = TOTAUX.get(str(genre).lower())
                if not c or not fonction:
                    avertissements.append(f"Feuille {feuille.title} : total ignoré pour « {reference} ».")
                    continue
                lettre = get_column_letter(c)
                cellule = feuille.cell(ligne_total, c, f"={fonction}({lettre}2:{lettre}{derniere_ligne})")
                if fonction != "COUNTA":
                    cellule.number_format = feuille.cell(derniere_ligne, c).number_format
            # Le mot de la ligne de totaux vient du modèle, dans la langue du classeur : aucun mot écrit ici.
            if feuille.cell(ligne_total, 1).value is None and spec.get("libelle_total"):
                _ecrire(feuille.cell(ligne_total, 1), str(spec["libelle_total"]), avertissements)
            for c in range(1, len(en_tetes) + 1):
                cellule = feuille.cell(ligne_total, c)
                cellule.font = Font(bold=True, color=_texte_sur(accent))
                cellule.fill = PatternFill("solid", fgColor=accent)

        # Cellules isolées (hypothèses, taux, notes), placées librement.
        for adresse, valeur in (spec.get("cellules") or {}).items():
            if not re.fullmatch(r"[A-Z]{1,2}[1-9]\d{0,4}", str(adresse)):
                avertissements.append(f"Feuille {feuille.title} : adresse de cellule invalide « {adresse} ».")
                continue
            _ecrire(feuille[adresse], valeur, avertissements)
        for adresse, genre in (spec.get("formats_cellules") or {}).items():
            if re.fullmatch(r"[A-Z]{1,2}[1-9]\d{0,4}", str(adresse)):
                feuille[adresse].number_format = FORMATS.get(str(genre).lower(), str(genre))

        if en_tetes:
            feuille.freeze_panes = "A2"
            feuille.auto_filter.ref = f"A1:{get_column_letter(len(en_tetes))}{derniere_ligne}"
        _ajuster_largeurs(feuille)
        _ajouter_graphiques(feuille, spec, en_tetes, derniere_ligne, avertissements)
        feuille.page_setup.orientation = "landscape"
        feuille.page_setup.fitToHeight = 0
        feuille.sheet_properties.pageSetUpPr.fitToPage = True

    tampon = io.BytesIO()
    classeur.save(tampon)
    return tampon.getvalue(), avertissements
