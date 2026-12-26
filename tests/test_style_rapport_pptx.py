"""Style « rapport » des présentations (core/style_rapport_pptx.py)."""
import io

from pptx import Presentation
from pptx.enum.chart import XL_CHART_TYPE

from core import langages_pptx
from core.generation_pptx_riche import construire_presentation

_PALETTE = {"fond": "101418", "texte": "EDEDED", "principale": "7FD1AE", "accent": "E8735A", "couverture": "1E3A34"}


def _construire(diapositives):
    octets, avertissements = construire_presentation("Bilan", diapositives, "Offre", _PALETTE, langage="rapport",
                                                     police_titre="Arial", police_corps="Calibri")
    assert avertissements == []
    return Presentation(io.BytesIO(octets))


def test_le_camembert_devient_un_anneau_avec_la_part_au_centre():
    p = _construire([{"titre": "Retour", "graphique": {"type": "camembert", "categories": ["Oui", "Non"],
                                                       "series": [{"valeurs": [38, 62]}]}}])
    formes = p.slides[1].shapes
    assert [f.chart.chart_type for f in formes if f.has_chart] == [XL_CHART_TYPE.DOUGHNUT]
    assert "38\u00a0%" in [f.text_frame.text for f in formes if f.has_text_frame]


def test_les_etapes_ont_un_grand_numero_et_les_polices_des_empattements():
    p = _construire([{"titre": "Etapes", "schema": {"type": "processus", "etapes": ["Demande", "Fichier"]}}])
    etapes = [f for f in p.slides[1].shapes if f.name.startswith("classinus_schema_etape_")]
    assert [e.text_frame.paragraphs[0].runs[0].text for e in etapes] == ["1", "2"]
    assert etapes[0].text_frame.paragraphs[0].runs[0].font.size.pt == 110
    from core.theme_pptx import lire_reglages
    assert lire_reglages(p)["police"] == lire_reglages(p)["corps"] == "Cambria"


def test_rapport_n_est_jamais_tire_au_hasard():
    assert all(langages_pptx.choisir_automatiquement(f"Titre {n}") != "rapport" for n in range(200))


def test_rapport_se_construit_avec_schema_anime_sans_sortir_de_la_page():
    p = _construire([{"titre": "Partie"}, {"titre": "Points", "contenu": "- a\n- b\n- c"},
                     {"titre": "Etapes", "schema": {"type": "cycle", "etapes": ["A", "B", "C"]}, "animation": "etapes"}])
    for diapositive in p.slides:
        for forme in diapositive.shapes:
            assert forme.left + forme.width <= p.slide_width and forme.top + forme.height <= p.slide_height
    assert p.slides[len(p.slides) - 1]._element.findall(".//{*}spTgt")
