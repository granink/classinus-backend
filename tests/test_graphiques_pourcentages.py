"""Un graphique ne mélange pas des pourcentages et des montants sur la même échelle."""
import unittest

from core.generation_excel_riche import construire_classeur, preparer_classeur


def _series(valeurs=None):
    graphique = {"type": "colonnes"}
    if valeurs:
        graphique["valeurs"] = valeurs
    avertissements = []
    plan = preparer_classeur(
        "Essai", ["Mois", "Ventes", "Marge"], [["Janvier", 1200, 0.3], ["Février", 1400, 0.4]], None, None, None,
        avertissements, ["texte", "montant", "pourcentage"], [graphique], None, None, False,
    )
    import io

    from openpyxl import load_workbook

    feuille = load_workbook(io.BytesIO(construire_classeur(plan, avertissements))).worksheets[0]
    return [serie.tx.strRef.f for serie in feuille._charts[0].series], avertissements


class TestGraphiquesPourcentages(unittest.TestCase):
    def test_choix_automatique_ecarte_le_pourcentage(self):
        series, avertissements = _series()
        self.assertEqual(len(series), 1)
        self.assertIn("B", series[0])
        self.assertEqual(avertissements, [])

    def test_melange_demande_est_signale(self):
        series, avertissements = _series(["Ventes", "Marge"])
        self.assertEqual(len(series), 1)
        self.assertIn("Marge", avertissements[0])

    def test_pourcentages_seuls_restent_traces(self):
        series, _ = _series(["Marge"])
        self.assertIn("C", series[0])
