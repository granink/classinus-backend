"""Graphiques du générateur PDF (24/12/2026) : bloc dessiné, jamais de code brut, repli sans perte."""

import pytest

pytest.importorskip("weasyprint")

from core.generation_pdf_riche import construire_html


def _bloc(type_="colonnes", titre="Vitesse", tableau="| t | v |\n|---|---|\n| 1 | 9,8 |\n| 2 | 19,6 |\n"):
    return f":::graphique {type_} {titre}\n{tableau}:::\n"


def _rendu(contenu, langue="fr"):
    rendu = {"formules": 0, "images": 0, "graphiques": 0, "debut": 0.0, "avertissements": [], "langue": langue}
    return construire_html("T", contenu, {}, rendu), rendu


@pytest.mark.parametrize("type_", ["colonnes", "barres", "ligne", "camembert"])
def test_chaque_type_est_dessine_avec_sa_legende(type_):
    page, rendu = _rendu(_bloc(type_))
    assert ":::" not in page
    assert 'class="figure graphique"' in page and "Figure 1 : Vitesse" in page
    assert rendu["avertissements"] == []


def test_numerotation_et_plusieurs_series_en_anglais():
    tableau = "| Month | A | B |\n|---|---|---|\n| Jan | 1 | 2 |\n| Feb | 3 | 4 |\n"
    page, rendu = _rendu(_bloc("line", "One", tableau) + "\n" + _bloc("bar", "Two", tableau), "en")
    assert "Figure 1: One" in page and "Figure 2: Two" in page
    assert rendu["avertissements"] == []


@pytest.mark.parametrize("contenu", [
    _bloc("radar"),
    _bloc("camembert", tableau="| a | v |\n|---|---|\n| x | -1 |\n| y | 2 |\n"),
    _bloc(tableau="| a | v |\n|---|---|\n| x | beaucoup |\n"),
])
def test_bloc_inutilisable_garde_le_tableau(contenu):
    page, rendu = _rendu(contenu)
    assert ":::" not in page and "<table>" in page
    assert len(rendu["avertissements"]) == 1


def test_dans_un_encadre_la_fermeture_reste_juste():
    page, _rendu_ = _rendu(":::info\n" + _bloc("radar") + "Suite.\n:::\n\nAprès.")
    assert ":::" not in page
    assert page.index("Suite.") < page.index("</div>") < page.index("Après.")


def test_deux_couleurs_proches_ne_se_suivent_pas():
    from core.graphiques_word import palette_graphique

    proches = palette_graphique({"couleur_accent": "268A1F", "couleur_titre_document": "237D1F"})
    assert proches[0] == "237D1F" and "268A1F" not in proches
    assert palette_graphique({"couleur_accent": "C0392B", "couleur_titre_document": "237D1F"})[1] == "C0392B"
