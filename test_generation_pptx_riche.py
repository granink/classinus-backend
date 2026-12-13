"""Tests du générateur PowerPoint (mises en page, remplissage, formules, images intégrées)."""
import base64
import io

from PIL import Image
from pptx import Presentation

from core.generation_pptx_riche import PARAMETRES, construire_presentation

COULEURS = {"principale": "1F4E79", "accent": "E07A1F", "couverture": "1F4E79", "fond": "FFFFFF", "texte": "1A1A1A"}


def _construire(diapositives, **kw):
    octets, avertissements = construire_presentation("Titre", diapositives, "", COULEURS, **kw)
    return Presentation(io.BytesIO(octets)), avertissements


def _hors_page(presentation):
    l, h = presentation.slide_width, presentation.slide_height
    return [(n, f.name) for n, d in enumerate(presentation.slides, 1) for f in d.shapes
            if f.left is not None and (f.left < 0 or f.top < 0 or f.left + f.width > l + 10 or f.top + f.height > h + 10)
            and f.shape_type != 1]


def test_quatorze_puces_tiennent_sur_une_diapositive():
    texte = "\n".join(f"- Point numéro {i} avec un texte assez descriptif pour la démonstration" for i in range(1, 15))
    p, _ = _construire([{"titre": "Plan", "contenu": texte}])
    assert len(p.slides) == 2  # couverture + une seule page
    assert "14" in "".join(f.text_frame.text for f in p.slides[1].shapes if f.has_text_frame)


def test_rien_n_est_perdu_sur_un_tres_long_texte():
    texte = "\n".join(f"- Ligne {i} " + "mot " * 25 for i in range(1, 60))
    p, _ = _construire([{"titre": "Long", "contenu": texte}])
    tout = " ".join(f.text_frame.text for d in p.slides for f in d.shapes if f.has_text_frame)
    assert "Ligne 1 " in tout and "Ligne 59 " in tout
    assert len(p.slides) > 2


def test_formule_complexe_dans_une_phrase_est_dessinee():
    p, _ = _construire([{"titre": "Moyenne", "contenu": "- Elle vaut $\\mu = \\frac{1}{n}\\sum_{i} x_i$ ici"}])
    images = [f for f in p.slides[1].shapes if f.shape_type == 13]
    assert len(images) == 1


def test_formule_simple_reste_du_texte():
    p, _ = _construire([{"titre": "Var", "contenu": "- Variance $\\sigma^2$"}])
    assert not [f for f in p.slides[1].shapes if f.shape_type == 13]


def test_tableau_remplit_la_page():
    p, _ = _construire([{"titre": "T", "tableau": {"en_tetes": ["A", "B"], "lignes": [["1", "2"]]}}])
    tableau = next(f for f in p.slides[1].shapes if f.has_table)
    assert tableau.height > p.slide_height * 0.3


def test_colonnes_chiffres_citation():
    p, av = _construire([
        {"titre": "C", "colonnes": [{"titre": "A", "contenu": "- x"}, {"titre": "B", "contenu": "- y"}]},
        {"titre": "N", "chiffres": [{"valeur": "87 %", "libelle": "réussite"}]},
        {"titre": "Q", "citation": {"texte": "Une phrase.", "auteur": "Moi"}, "notes": "note"},
    ])
    assert len(p.slides) == 4 and not av
    assert p.slides[3].notes_slide.notes_text_frame.text == "note"
    assert not _hors_page(p)


def test_image_integree_data_uri():
    flux = io.BytesIO()
    Image.new("RGB", (40, 30), (255, 0, 0)).save(flux, "PNG")
    uri = "data:image/png;base64," + base64.b64encode(flux.getvalue()).decode()
    p, av = _construire([{"titre": "I", "image": {"url": uri, "legende": "x"}}])
    assert not av and [f for f in p.slides[1].shapes if f.shape_type == 13]


def test_decors_et_polices_nouveaux():
    for decor in ("angle", "pastilles", "double"):
        p, _ = _construire([{"titre": "S"}], decor=decor, police_titre="Cambria", police_corps="Verdana")
        assert len(p.slides) == 2 and not _hors_page(p)


def test_suite_garde_police_du_corps():
    octets, _ = construire_presentation("T", [{"titre": "a", "contenu": "- x"}], "", COULEURS, police_corps="Verdana")
    suite, _ = construire_presentation("T", [{"titre": "b", "contenu": "- y"}], "", {}, base=octets)
    polices = {r.font.name for d in Presentation(io.BytesIO(suite)).slides for f in d.shapes if f.has_text_frame
               for pa in f.text_frame.paragraphs for r in pa.runs}
    assert "Verdana" in polices


def test_parametres_coherents():
    assert PARAMETRES["tailles_corps_pt"] == sorted(PARAMETRES["tailles_corps_pt"], reverse=True)
