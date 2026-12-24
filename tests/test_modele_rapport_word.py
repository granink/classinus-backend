"""Modèle Word « rapport » (core/modele_rapport_word.py et modeles_documents/rapport.docx)."""
import io
import unittest

import docx

from core import conformite_documents, langages_documents
from core import generation_word_riche as word
from core import modele_rapport_word as modele


def _document(contenu="## Partie\n\nTexte", titre="Bilan", **options):
    octets = word.construire_document_word(titre, contenu, langage="rapport", **options)
    return docx.Document(io.BytesIO(octets)), octets


class ModeleRapport(unittest.TestCase):
    def test_couverture_remplie_et_reconnue(self):
        document, _ = _document(page_de_garde=True, sous_titre="Sous", auteur="Équipe", date="2026")
        textes = [p.text for p in document.paragraphs]
        for attendu in ("Bilan", "Sous", "Équipe", "2026"):
            self.assertIn(attendu, textes)
        self.assertFalse(any("{" in t for t in textes))
        self.assertTrue(conformite_documents._a_une_page_de_garde(document.element.body))

    def test_champs_vides_retires(self):
        document, _ = _document(page_de_garde=True)
        self.assertFalse(any("{" in p.text for p in document.paragraphs))

    def test_sans_page_de_garde_pas_de_couverture(self):
        document, _ = _document()
        self.assertEqual(document.paragraphs[0].style.name, "Title")
        self.assertEqual(document.paragraphs[1].text, "Partie")

    def test_couleurs_du_document_et_plus_aucune_couleur_repere(self):
        document, _ = _document(page_de_garde=True, couleurs={"principale": "14532D", "accent": "8B1E3F"})
        xml = document.element.xml + document.styles.element.xml
        self.assertIn("14532D", xml)
        self.assertIn("8B1E3F", xml)
        for repere in (modele.PRINCIPALE, modele.ACCENT):
            self.assertNotIn(repere, xml)

    def test_la_suite_garde_le_modele(self):
        _, octets = _document(page_de_garde=True)
        suite = docx.Document(io.BytesIO(word.construire_document_word("Bilan", "## Suite", document_existant=octets)))
        self.assertEqual(word._lire_options(suite)["langage"], "rapport")
        self.assertEqual([p.text for p in suite.paragraphs].count("Bilan"), 1)

    def test_paysage(self):
        document, _ = _document(page_de_garde=True, orientation="paysage")
        section = document.sections[0]
        self.assertGreater(section.page_width, section.page_height)

    def test_nom_reconnu_et_autres_versions(self):
        self.assertEqual(langages_documents.nom_valide("Rapport"), "rapport")
        self.assertIn(langages_documents.autre_langage("Bilan", "rapport", 1), langages_documents.NOMS)
        self.assertNotIn("rapport", langages_documents.NOMS)


if __name__ == "__main__":
    unittest.main()
