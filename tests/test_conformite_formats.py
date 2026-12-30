"""Vérification de la demande pour PowerPoint, Excel et PDF (core/conformite_formats.py)."""
import io
import unittest

from openpyxl import Workbook
from pptx import Presentation

from core import conformite_formats as conformite


def _octets(document) -> bytes:
    tampon = io.BytesIO()
    document.save(tampon)
    return tampon.getvalue()


def _presentation(nombre: int) -> bytes:
    presentation = Presentation()
    for numero in range(nombre):
        presentation.slides.add_slide(presentation.slide_layouts[5]).shapes.title.text = f"Page {numero}"
    return _octets(presentation)


class TestPowerPoint(unittest.TestCase):
    def test_nombre_de_diapositives(self):
        self.assertEqual(conformite.verifier("powerpoint", _presentation(13), ["diapositives:12"]), [])
        self.assertIn("8 diapositives", conformite.verifier("powerpoint", _presentation(8), ["diapositives:12"])[0])

    def test_graphique_tableau_et_phrase_interdite(self):
        ecarts = conformite.verifier("powerpoint", _presentation(2), ["graphique", "tableau", "interdit:page 1"])
        self.assertEqual(len(ecarts), 3)


class TestExcel(unittest.TestCase):
    def _classeur(self):
        classeur = Workbook()
        classeur.active.title = "Janvier"
        classeur.active.append(["Poste", "Montant"])
        classeur.active.append(["Loyer", 300])
        classeur.active.append(["Total", "=SUM(B2:B2)"])
        return _octets(classeur)

    def test_conforme(self):
        exigences = ["feuilles:1", "feuille:janvier", "colonne:montant", "totaux"]
        self.assertEqual(conformite.verifier("excel", self._classeur(), exigences), [])

    def test_ecarts(self):
        exigences = ["feuilles:12", "feuille:Mars", "colonne:Date", "graphique", "liste_deroulante"]
        self.assertEqual(len(conformite.verifier("excel", self._classeur(), exigences)), 5)


class TestPdf(unittest.TestCase):
    def test_pages_paysage_et_sommaire(self):
        from weasyprint import HTML

        pdf = HTML(string="<p>Sommaire</p>").write_pdf()
        self.assertEqual(conformite.verifier("pdf", pdf, ["pages:1", "sommaire"]), [])
        self.assertEqual(len(conformite.verifier("pdf", pdf, ["pages:10", "paysage"])), 2)


class TestDemandes(unittest.TestCase):
    def test_demande_inconnue_rappelee_au_modele(self):
        ecarts = conformite.verifier("pdf", b"x", ["un ton formel"])
        self.assertIn("un ton formel", ecarts[0])

    def test_fichier_illisible_ou_sans_exigence(self):
        self.assertEqual(conformite.verifier("excel", b"x", ["totaux"]), [])
        self.assertEqual(conformite.verifier("excel", b"x", None), [])


if __name__ == "__main__":
    unittest.main()
