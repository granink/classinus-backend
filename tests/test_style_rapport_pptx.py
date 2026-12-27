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


def test_un_pourcentage_des_chiffres_devient_un_anneau():
    chiffres = [{"valeur": "1 200", "libelle": "Réponses"}, {"valeur": "38 %", "libelle": "Favorables"},
                {"valeur": "4", "libelle": "Sites"}]
    p = _construire([{"titre": "Bilan", "chiffres": chiffres}])
    formes = p.slides[1].shapes
    assert [list(f.chart.series[0].values) for f in formes if f.has_chart] == [[38, 62]]
    for forme in formes:
        assert forme.left + forme.width <= p.slide_width and forme.top + forme.height <= p.slide_height


def test_une_variation_ne_fait_pas_d_anneau():
    p = _construire([{"titre": "Bilan", "chiffres": [{"valeur": "+38 %", "libelle": "a"}]}])
    assert not [f for f in p.slides[1].shapes if f.has_chart]


def test_la_valeur_au_centre_tient_dans_le_trou_de_l_apercu():
    from core.style_rapport_pptx import taille_au_centre

    # 4 pouces de côté : le trou de l'aperçu fait environ 1,8 pouce de large.
    for valeur, em in (("38 %", 2.49), ("100 %", 3.11), ("99,99 %", 4.03)):
        assert taille_au_centre(valeur, 4.0) * em / 72 <= 1.5
