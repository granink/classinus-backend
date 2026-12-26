import io
import unittest

from pptx import Presentation
from pptx.enum.chart import XL_LABEL_POSITION
from pptx.oxml.ns import qn

from core import generation_pptx_riche


def _graphique(type_graphique, series, categories=("Vélos", "Trottinettes", "Accessoires")):
    diapo = {"titre": "Résultats", "graphique": {
        "type": type_graphique, "categories": list(categories),
        "series": [{"nom": nom, "valeurs": valeurs} for nom, valeurs in series]}}
    octets, _ = generation_pptx_riche.construire_presentation("Essai", [diapo])
    formes = list(Presentation(io.BytesIO(octets)).slides[-1].shapes)
    textes = [f.text_frame.text for f in formes if f.has_text_frame]
    return next(f.chart for f in formes if f.has_chart), textes


class HabillageDesGraphiques(unittest.TestCase):
    def test_colonnes_valeurs_ecrites_sans_echelle_ni_titre(self):
        graphique, textes = _graphique("colonnes", [("TND", [9500, 12400, 3100])])
        self.assertTrue(graphique.plots[0].data_labels.show_value)
        self.assertEqual(graphique.plots[0].data_labels.number_format, "#,##0")
        self.assertFalse(graphique.value_axis.visible)
        self.assertFalse(graphique.has_title)
        self.assertIn("TND", textes)

    def test_barres_dans_l_ordre_donne_avec_decimales(self):
        graphique, _ = _graphique("barres", [("Écart", [1.5, -2.25, 3])])
        self.assertTrue(graphique.category_axis.reverse_order)
        self.assertEqual(graphique.plots[0].data_labels.number_format, "#,##0.00")

    def test_graphique_charge_garde_l_echelle(self):
        mois = [str(n) for n in range(14)]
        graphique, _ = _graphique("colonnes", [("TND", list(range(14)))], mois)
        self.assertTrue(graphique.value_axis.visible)
        self.assertFalse(graphique.plots[0].has_data_labels)

    def test_courbes_derniere_valeur_seulement(self):
        graphique, textes = _graphique("ligne", [("Ventes", [40, 52, 61]), ("Locations", [22, 35, 62])])
        self.assertTrue(graphique.value_axis.visible)
        for serie in graphique.plots[0].series:
            self.assertTrue(serie.points[2].data_label._dLbl is not None)
        self.assertNotIn("Ventes", textes)

    def test_camembert_pourcentages_lisibles_sur_chaque_part(self):
        graphique, _ = _graphique("camembert", [("Part", [60, 37, 3])])
        parts = graphique.plots[0].series[0].points
        for rang in range(3):
            xml = parts[rang].data_label._dLbl
            self.assertEqual(xml.find(qn("c:showPercent")).get("val"), "1")
            self.assertEqual(xml.find(qn("c:showVal")).get("val"), "0")
        self.assertEqual(parts[0].data_label.position, XL_LABEL_POSITION.CENTER)
        self.assertEqual(parts[2].data_label.position, XL_LABEL_POSITION.OUTSIDE_END)


if __name__ == "__main__":
    unittest.main()
