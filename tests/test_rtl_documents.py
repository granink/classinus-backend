# Copyright (c) 2026 Bourama. All rights reserved. See LICENSE.
"""Écriture de droite à gauche."""
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from docx import Document
    from docx.oxml.ns import qn
    from pptx import Presentation

    from core import rtl_documents
except ImportError:  # pragma: no cover
    Document = None

ARABE = "تقرير المبيعات لعام 2026"


@unittest.skipIf(Document is None, "bibliothèques de documents absentes")
class TestDroiteAGauche(unittest.TestCase):
    def test_word_arabe_oriente_et_francais_intact(self):
        document = Document()
        document.add_paragraph(ARABE)
        document.add_paragraph(ARABE + " " + ARABE)
        document.add_paragraph("Un paragraphe en français")
        tableau = document.add_table(rows=1, cols=2)
        tableau.cell(0, 0).text = "الشهر"
        rtl_documents.orienter_word(document)
        oriente = [p._p.pPr is not None and p._p.pPr.find(qn("w:bidi")) is not None for p in document.paragraphs]
        self.assertEqual(oriente, [True, True, False])
        self.assertTrue(document.paragraphs[0].runs[0].font.rtl)
        self.assertIsNotNone(tableau._tbl.tblPr.find(qn("w:bidiVisual")))

    def test_powerpoint(self):
        presentation = Presentation()
        diapositive = presentation.slides.add_slide(presentation.slide_layouts[1])
        diapositive.shapes.title.text = ARABE
        rtl_documents.orienter_pptx(presentation)
        paragraphe = diapositive.shapes.title.text_frame.paragraphs[0]._p
        self.assertEqual(paragraphe.pPr.get("rtl"), "1")
        self.assertEqual(paragraphe.pPr.get("algn"), "r")

    def test_html(self):
        entier = rtl_documents.orienter_html(f"<html lang='fr'><head></head><body><p>{ARABE}</p></body></html>")
        self.assertIn('<html dir="rtl"', entier)
        mixte = rtl_documents.orienter_html(
            f"<html><head></head><body><p>{'Une longue phrase en français. ' * 5}</p><p>{ARABE}</p></body></html>"
        )
        self.assertNotIn('<html dir="rtl"', mixte)
        self.assertEqual(mixte.count('dir="rtl">'), 1)
        francais = "<html><head></head><body><p>Bonjour</p></body></html>"
        self.assertEqual(rtl_documents.orienter_html(francais), francais)


if __name__ == "__main__":
    unittest.main()
