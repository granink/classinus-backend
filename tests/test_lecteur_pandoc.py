"""Lecture des textes du modèle par Pandoc avant le dessin du Word. Chaque nouveau raté repéré devient un cas ici."""
import io
import shutil

import docx
import pytest
from docx.oxml.ns import qn

from core import lecteur_pandoc
from core.generation_word_riche import construire_document_word

pytestmark = pytest.mark.skipif(not shutil.which("pandoc"), reason="pandoc absent")


def _document(markdown):
    return docx.Document(io.BytesIO(construire_document_word("", markdown, langue="fr")))


def _texte(document):
    return "".join(t.text or "" for t in document.element.body.iter(qn("w:t")))


@pytest.mark.parametrize("markdown", [
    "a | b\n---|---\n1 | 2",
    "Voici les résultats :\n| a | b |\n|---|---|\n| 1 | 2 |",
    "| x | y |\n|---|---|\n| $|\\rho|<1$ | oui |",
    "::: note\n| a | b |\n|---|---|\n| 1 | 2 |\n:::",
])
def test_tableaux(markdown):
    document = _document(markdown)
    assert len(document.tables) >= 1
    assert "|---" not in _texte(document) and ":::" not in _texte(document)


def test_gras_coupe_sur_deux_lignes():
    assert "**" not in _texte(_document("Un **mot\ncoupé** ici."))


def test_lignes_separees_restent_separees():
    assert lecteur_pandoc.relire_markdown("Nom : Awa\nVille : Tunis") == "Nom : Awa\nVille : Tunis"


def test_caracteres_speciaux_sans_barre_oblique():
    texte = "Le fichier mon_fichier_final.csv coûte 5 $ * 2, soit # 10 $."
    assert lecteur_pandoc.relire_markdown(texte) == texte


def test_bloc_graphique_intact():
    bloc = "::: graphique colonnes Ventes\nMois | Total\njanvier | 4\n:::"
    assert lecteur_pandoc.relire_markdown(bloc) == bloc


def test_formule_jamais_fermee_reste_visible():
    assert "La suite du texte" in _texte(_document("$$\ny = x\n\nLa suite du texte continue."))


def test_sans_pandoc_le_texte_ne_change_pas(monkeypatch):
    monkeypatch.setattr(lecteur_pandoc.shutil, "which", lambda _: None)
    assert lecteur_pandoc.relire_markdown("a | b\n---|---\n1 | 2") == "a | b\n---|---\n1 | 2"
