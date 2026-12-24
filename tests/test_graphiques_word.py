"""Graphiques du générateur Word (24/12/2026) : vrai graphique, légende numérotée, repli sans perte."""

import io
import unittest

import docx
from docx.opc.constants import RELATIONSHIP_TYPE

from core.generation_word_riche import construire_document_word
from core.graphiques_word import _nombre

TABLEAU = "| Mois | Revenu (TND) |\n|---|---|\n| Janvier | 1 200 |\n| Février | 1 450,5 |\n"


def _bloc(type_, titre="Revenus", tableau=TABLEAU):
    return f":::graphique {type_} {titre}\n{tableau}:::\n"


def _graphiques(octets):
    document = docx.Document(io.BytesIO(octets))
    return document, [r.target_part for r in document.part.rels.values() if r.reltype == RELATIONSHIP_TYPE.CHART]


class GraphiquesWordTest(unittest.TestCase):
    def test_chaque_type_cree_un_vrai_graphique_avec_classeur(self):
        for type_, balise in (("colonnes", b"barChart"), ("barres", b"barChart"), ("ligne", b"lineChart"),
                              ("camembert", b"pieChart"), ("pie", b"pieChart")):
            avertissements = []
            document, parties = _graphiques(construire_document_word("T", _bloc(type_), avertissements=avertissements))
            self.assertEqual(len(parties), 1, type_)
            self.assertIn(balise, parties[0].blob)
            self.assertIn(RELATIONSHIP_TYPE.PACKAGE, [r.reltype for r in parties[0].rels.values()])
            self.assertEqual(avertissements, [])
            self.assertEqual(len(document.tables), 0)

    def test_suite_d_un_document_numerote_les_figures(self):
        premier = construire_document_word("T", _bloc("colonnes", "Un"))
        document, parties = _graphiques(construire_document_word("T", _bloc("ligne", "Deux"), document_existant=premier))
        textes = [p.text for p in document.paragraphs]
        self.assertEqual(len({str(p.partname) for p in parties}), 2)
        self.assertIn("Figure 1 : Un", textes)
        self.assertIn("Figure 2 : Deux", textes)

    def test_donnees_inutilisables_gardent_le_tableau(self):
        mauvais = "| Mois | Note |\n|---|---|\n| Janvier | bonne |\n"
        avertissements = []
        contenu = ":::info\n" + _bloc("colonnes", tableau=mauvais) + "Suite encadrée\n:::\n"
        document, parties = _graphiques(construire_document_word("T", contenu, avertissements=avertissements))
        self.assertEqual(parties, [])
        self.assertEqual(document.tables[0].rows[1].cells[1].text, "bonne")
        self.assertEqual(len(avertissements), 1)
        suite = next(p for p in document.paragraphs if p.text == "Suite encadrée")
        self.assertIn("w:shd", suite._p.xml)

    def test_type_inconnu_ne_perd_rien(self):
        avertissements = []
        document, parties = _graphiques(construire_document_word("T", _bloc("radar"), avertissements=avertissements))
        self.assertEqual(parties, [])
        self.assertEqual(len(document.tables), 1)
        self.assertNotIn(":::", "\n".join(p.text for p in document.paragraphs))

    def test_lecture_des_nombres(self):
        self.assertEqual(_nombre("1 200 TND", "fr"), 1200)
        self.assertEqual(_nombre("12,5 %", "fr"), 12.5)
        self.assertEqual(_nombre("1,200", "en"), 1200)
        self.assertEqual(_nombre("1.234,5", "fr"), 1234.5)
        self.assertIsNone(_nombre("environ 3", "fr"))


if __name__ == "__main__":
    unittest.main()
