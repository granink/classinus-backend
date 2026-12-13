"""Classeurs Excel complets (13/12/2026) : formules, totaux, graphiques, formules interdites, recalcul."""

import io
import os, sys, unittest

RACINE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "core"))
os.environ.setdefault("SUPABASE_URL", "https://x.supabase.co")
os.environ.setdefault("SUPABASE_SECRET", "x")
os.environ.setdefault("R2_ENDPOINT", "https://r2.test")
os.environ.setdefault("R2_ACCESS_KEY_ID", "t")
os.environ.setdefault("R2_SECRET_ACCESS_KEY", "t")
os.environ.setdefault("R2_BUCKET_NAME", "t")

from openpyxl import load_workbook

from core import recalcul_excel
from core.conversion_office import conversion_disponible
from core.generation_excel_riche import construire_classeur


def _feuille(lignes, **autres):
    return {"nom": "Ventes", "en_tetes": ["Article", "Qte", "Prix", "Montant"], "lignes": lignes, **autres}


class TestClasseur(unittest.TestCase):
    def test_formules_totaux_formats_et_graphique(self):
        contenu, avertissements = construire_classeur("T", [_feuille(
            [["Riz", 3, 1500, "=B2*C2"]], totaux={"Montant": "somme"}, formats={"Prix": "montant"},
            graphiques=[{"type": "colonnes", "categories": "Article", "series": ["Montant"]}],
        )], {"principale": "0B5C7A"})
        feuille = load_workbook(io.BytesIO(contenu))["Ventes"]
        self.assertEqual(avertissements, [])
        self.assertEqual(feuille["D3"].value, "=SUM(D2:D2)")
        self.assertEqual(feuille["C2"].number_format, "#,##0.00")
        self.assertEqual(feuille.freeze_panes, "A2")
        self.assertTrue(feuille["A1"].fill.fgColor.rgb.endswith("0B5C7A"))

    def test_formules_interdites_ecrites_en_texte(self):
        for formule in ('=WEBSERVICE("http://x.test")', "='file:///etc/passwd'#$S.A1", "=cmd|' /C calc'!A0"):
            contenu, avertissements = construire_classeur("T", [_feuille([[formule]])])
            self.assertEqual(load_workbook(io.BytesIO(contenu))["Ventes"]["A2"].data_type, "s", formule)
            self.assertTrue(avertissements)

    def test_noms_de_feuilles_en_double_et_demande_vide(self):
        contenu, _ = construire_classeur("T", [_feuille([]), _feuille([])])
        self.assertEqual(load_workbook(io.BytesIO(contenu)).sheetnames, ["Ventes", "Ventes 2"])
        with self.assertRaises(ValueError):
            construire_classeur("T", [])

    @unittest.skipUnless(conversion_disponible(), "LibreOffice absent")
    def test_le_recalcul_signale_les_erreurs(self):
        contenu, _ = construire_classeur("T", [_feuille([["Riz", 3, 1500, "=B2*C2"], ["Mil", 0, 900, "=C3/B3"]])])
        controle = recalcul_excel.verifier_formules(contenu)
        self.assertTrue(controle["verifie"])
        self.assertIn("Ventes!D2 = 4500", controle["valeurs"])
        self.assertIn("#DIV/0!", controle["erreurs"][0])


if __name__ == "__main__":
    unittest.main()
