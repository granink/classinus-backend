import io
import sys

import docx
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.path.append("core")  # comme les autres tests

from core.extraction_contenu import extraire_texte_docx as extraire_contenu  # noqa: E402
from core.extraction_documents import extraire_texte_docx as extraire_document  # noqa: E402


def _correction(balise, balise_texte, texte):
    enveloppe, execution, element = OxmlElement(balise), OxmlElement("w:r"), OxmlElement(balise_texte)
    element.text = texte
    element.set(qn("xml:space"), "preserve")
    execution.append(element)
    enveloppe.append(execution)
    return enveloppe


def _word_corrige() -> bytes:
    document = docx.Document()
    cellule = document.add_table(rows=1, cols=1).cell(0, 0)
    for paragraphe in (document.add_paragraph("Délai de "), cellule.paragraphs[0]):
        paragraphe._p.append(_correction("w:del", "w:delText", "30"))
        paragraphe._p.append(_correction("w:ins", "w:t", "15"))
        paragraphe.add_run(" jours")
    tampon = io.BytesIO()
    document.save(tampon)
    return tampon.getvalue()


def test_lecture_de_la_version_finale():
    contenu = _word_corrige()
    for extraire in (extraire_contenu, extraire_document):
        texte = extraire(contenu)
        assert "Délai de 15 jours" in texte
        assert "30" not in texte
        assert "15 jours" in texte.split("\n")[-1]
