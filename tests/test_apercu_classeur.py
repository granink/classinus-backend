"""L'aperçu d'un classeur envoyé au modèle montre toutes les colonnes (défaut signalé le 25/12/2026)."""

import io

from openpyxl import Workbook, load_workbook

from core.apercu_classeur import ajuster_a_la_largeur


def _classeur(colonnes: int) -> bytes:
    classeur = Workbook()
    feuille = classeur.active
    feuille.sheet_properties.tabColor = "1F6F5B"
    for rang in range(1, colonnes + 1):
        feuille.cell(row=1, column=rang, value=f"Colonne {rang}")
        feuille.column_dimensions[feuille.cell(row=1, column=rang).column_letter].width = 30
    tampon = io.BytesIO()
    classeur.save(tampon)
    return tampon.getvalue()


def test_la_copie_est_ajustee_a_la_largeur():
    feuille = load_workbook(io.BytesIO(ajuster_a_la_largeur(_classeur(6)))).active
    assert feuille.sheet_properties.pageSetUpPr.fitToPage
    assert feuille.page_setup.fitToWidth == 1
    assert feuille.page_setup.fitToHeight == 0


def test_une_feuille_tres_large_garde_sa_pagination():
    original = _classeur(40)
    assert ajuster_a_la_largeur(original) == original


def test_un_fichier_illisible_reste_tel_quel():
    assert ajuster_a_la_largeur(b"pas un classeur") == b"pas un classeur"
