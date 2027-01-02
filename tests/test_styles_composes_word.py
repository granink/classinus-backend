"""Les styles composés « grille », « revue » et « dossier » des documents Word et PDF."""
import io

import docx
import pytest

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


def test_pdf_dossier_signatures_et_garde_non_numerotee():
    rendu = {"langue": "fr", "avertissements": [], "images": 0, "debut": 0.0}
    page = construire_html("Bilan", MARKDOWN, {"langage": "dossier", "page_de_garde": True}, rendu)
    assert "Avis et signatures" in page
    assert "h1:not(.garde-titre):not(.titre-doc)::before" in page


def _marges_laterales(document):
    section = document.sections[0]
    return round(section.left_margin.cm, 1), round(section.right_margin.cm, 1)


def _retrait_numero(document):
    """Retrait gauche du numéro de partie, en twips (0 : il pend dans la marge)."""
    return int(document.part.numbering_part.element.xpath(
        "./w:abstractNum[w:lvl/w:lvlText[@w:val='%1']]/w:lvl/w:pPr/w:ind/@w:left")[-1])


def test_grille_reserve_sa_marge_quand_les_numeros_y_sont_poses():
    document = _word("grille")
    assert _marges_laterales(document) == (6.3, 2.5)
    assert _retrait_numero(document) == 0


@pytest.mark.parametrize("markdown", [
    "# Plan\n\nTexte.\n\n# Chapitre 1\n\nTexte.",
    "# **Partie 2** : suite\n\nTexte.",
    "## Seulement des sous titres\n\nTexte.",
    "Texte sans titre.\n\n```r\n# commentaire de code\n```\n",
])
def test_grille_sans_numeros_garde_des_marges_egales(markdown):
    assert _marges_laterales(_word("grille", markdown)) == (2.5, 2.5)


def test_grille_un_commentaire_de_code_n_est_pas_un_titre():
    document = _word("grille", "# Contexte\n\n```r\n# 1. lecture des données\n```\n")
    assert _marges_laterales(document) == (6.3, 2.5)
    assert "1. lecture des données" not in [p.text for p in document.paragraphs[:8]]


def test_grille_en_paysage_le_numero_reste_dans_la_page():
    octets = construire_document_word("Bilan", MARKDOWN, langage="grille", orientation="paysage")
    document = docx.Document(io.BytesIO(octets))
    assert _marges_laterales(document) == (2.5, 2.5)
    assert _retrait_numero(document) > 0


def test_grille_la_suite_d_un_document_garde_la_marge_du_debut():
    for debut, marges in ((MARKDOWN, (6.3, 2.5)), ("Une introduction.", (2.5, 2.5))):
        premiere = construire_document_word("Bilan", debut, langage="grille")
        suite = construire_document_word("Bilan", "# Suite\n\nTexte.", document_existant=premiere)
        document = docx.Document(io.BytesIO(suite))
        assert _marges_laterales(document) == marges
        assert document.styles["Heading 1"].element.pPr.numPr is not None
        assert (_retrait_numero(document) == 0) == (marges[0] > marges[1])
