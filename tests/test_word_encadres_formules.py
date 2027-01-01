# Copyright (c) 2026 Bourama. All rights reserved. See LICENSE.
"""Puces dans les encadrés, formules vides ou alignées, sauts de page, sommaire long, colonnes et validité."""
import io
import unittest

import docx
from docx.oxml.ns import qn

from core import generation_word_riche as word
from core.controle_fichier_word import problemes


def _document(markdown, **options):
    avertissements = []
    contenu = word.construire_document_word("Essai", markdown, avertissements=avertissements, **options)
    return docx.Document(io.BytesIO(contenu)), contenu, avertissements


def _sauts(document):
    return len(document.element.body.xpath('.//w:br[@w:type="page"]'))


class EncadresEtFormules(unittest.TestCase):
    def test_listes_dans_un_encadre(self):
        document, _, _ = _document(":::info\n- puce\n  - sous puce\n1. numéro\n:::")
        listes = [p for p in document.paragraphs if p.style.name.startswith("List")]
        self.assertEqual(len(listes), 3)
        for paragraphe in listes:
            forme = paragraphe.paragraph_format
            # La puce (retrait gauche moins retrait suspendu) reste au niveau du fond coloré.
            self.assertGreaterEqual(forme.left_indent + forme.first_line_indent, word.Cm(0.29))

    def test_matrice_vide_jamais_inseree(self):
        for markdown in ("$$Z_i = \\begin{pmatrix} \\end{pmatrix}$$", "Texte $Z_i = \\begin{pmatrix}\\end{pmatrix}$."):
            document, contenu, avertissements = _document(markdown)
            self.assertEqual(document.element.body.xpath(".//m:m"), [])
            self.assertEqual(problemes(contenu), [])
            self.assertTrue(avertissements)

    def test_formules_alignees_et_ponctuation_apres_les_dollars(self):
        for markdown in (
            "$$\\begin{aligned} E[\\rho_{FE}] &= a \\\\ &= b \\end{aligned}$$",
            "$$\nE[\\rho_{FE}] &= a\n$$",
            "$$\nE[\\rho_{FE}] = a\n$$.",
            "$$\nE[\\rho_{FE}] = a\n$$ (3.1)",
        ):
            document, _, _ = _document(markdown)
            self.assertTrue(document.element.body.xpath(".//m:oMath"), markdown)
            self.assertNotIn("$$", "".join(p.text for p in document.paragraphs))

    def test_numeros_gardes_dans_un_environnement(self):
        for markdown in (
            "$$\\begin{aligned} a &= b \\tag{1.2} \\\\ &= c \\tag{1.3} \\end{aligned}$$",
            "$$\\begin{aligned} a &= b \\end{aligned} \\tag{1.2} \\tag{1.3}$$",
        ):
            document, _, avertissements = _document(markdown)
            textes = [c.text for t in document.tables for c in t.rows[0].cells]
            self.assertIn("(1.2)\n(1.3)", textes, markdown)
            self.assertEqual(avertissements, [])

    def test_environnement_au_milieu_d_une_formule(self):
        document, _, avertissements = _document("$$Z_i = \\begin{aligned} a &= b \\end{aligned}$$")
        self.assertTrue(document.element.body.xpath(".//m:oMath"))
        self.assertNotIn("$$", "".join(p.text for p in document.paragraphs))
        self.assertEqual(avertissements, [])

    def test_message_en_anglais(self):
        _, _, avertissements = _document("$$\\begin{pmatrix}\\end{pmatrix}$$", langue="en")
        self.assertIn("could not be typeset", avertissements[0])

    def test_pas_de_page_vide(self):
        document, _, _ = _document("\\newpage\n# Un\nTexte\n\\newpage\n\n\\newpage\n# Deux\nTexte\n\\newpage")
        self.assertEqual(_sauts(document), 2)  # après le titre du document, puis entre les deux parties

    def test_sommaire_tres_long_garde_les_chapitres(self):
        markdown = "\n".join(f"# Chapitre {c}\n" + "\n".join(f"## Partie {p}\nTexte" for p in range(15))
                             for c in range(10))
        document, _, _ = _document(markdown, sommaire=True)
        self.assertEqual(len(document.element.body.xpath('.//w:instrText[contains(., "PAGEREF")]')), 10)

    def test_colonnes_avec_encadres_et_resume_en_pleine_largeur(self):
        prose = "Une phrase assez longue pour remplir la colonne. " * 12
        markdown = f"## Résumé\n{prose}\n# Partie\n{prose}\n:::info\n- point\n:::\n{prose}"
        for options in ({"langage": "revue"}, {"exigences": ["colonnes:2"]}):
            document, _, _ = _document(markdown, **options)
            colonnes = [s._sectPr.find(qn("w:cols")) for s in document.sections]
            self.assertEqual([c.get(qn("w:num")) if c is not None else None for c in colonnes].count("2"), 1)
            premiere = document.element.body.xpath("./w:p[w:pPr/w:sectPr]")[0]
            avant = [p.text for p in document.paragraphs[: [p._p for p in document.paragraphs].index(premiere)]]
            self.assertIn("Résumé", avant)


if __name__ == "__main__":
    unittest.main()
