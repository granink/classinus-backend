"""Les styles composés « grille », « revue » et « dossier » des documents Word et PDF."""
import io

import docx

from core import langages_documents, styles_composes_word
from core.generation_pdf_riche import construire_html
from core.generation_word_riche import construire_document_word

MARKDOWN = "# Contexte\n\nDu texte.\n\n# Résultats\n\n| Module | Délai |\n|---|---|\n| Voix | 3,0 |\n"


def _word(langage, markdown=MARKDOWN):
    octets = construire_document_word("Bilan", markdown, page_de_garde=True, auteur="Équipe", langage=langage)
    return docx.Document(io.BytesIO(octets))


def test_dossier_ajoute_la_page_de_signatures():
    premiere = [c.text for c in _word("dossier").tables[0].rows[0].cells]
    assert premiere == ["Rôle", "Nom", "Date", "Signature"]
    assert len(_word("grille").tables) == 1


def test_numeros_de_partie_sauf_titres_deja_numerotes():
    assert _word("grille").styles["Heading 1"].element.pPr.numPr is not None
    deja = _word("grille", "# 1. Contexte\n\nDu texte.")
    assert deja.styles["Heading 1"].element.pPr.numPr is None


def test_revue_met_la_longue_prose_sur_deux_colonnes():
    longue = "\n\n".join(["Une phrase assez longue pour compter. " * 15] * 2)
    theme = {"langage": "revue"}
    assert styles_composes_word.preparer_markdown(longue, theme).startswith(":::colonnes 2")
    assert styles_composes_word.preparer_markdown(longue, {"langage": "grille"}) == longue


def test_word_sans_langage_evite_les_gardes_identiques():
    tires = {langages_documents.choisir_pour_word(f"Titre {i}") for i in range(60)}
    assert set(langages_documents.COMPOSES) <= tires
    assert not tires & {"moderne", "entreprise", "magazine", "rapport"}


def test_pdf_dossier_signatures_et_garde_non_numerotee():
    rendu = {"langue": "fr", "avertissements": [], "images": 0, "debut": 0.0}
    page = construire_html("Bilan", MARKDOWN, {"langage": "dossier", "page_de_garde": True}, rendu)
    assert "Avis et signatures" in page
    assert "h1:not(.garde-titre):not(.titre-doc)::before" in page
