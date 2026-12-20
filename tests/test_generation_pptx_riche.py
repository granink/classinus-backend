"""Tests du générateur PowerPoint (mises en page, remplissage, formules, images intégrées)."""
import base64
import io

from PIL import Image
from pptx import Presentation

from core import theme_pptx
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
    presentation = Presentation(io.BytesIO(suite))
    polices = {r.font.name for d in presentation.slides for f in d.shapes if f.has_text_frame
               for pa in f.text_frame.paragraphs for r in pa.runs}
    assert "+mn-lt" in polices  # le corps suit la police du thème
    assert theme_pptx._police_du_theme(theme_pptx._racine_theme(presentation)[1], "minorFont") == "Verdana"


def test_parametres_coherents():
    assert PARAMETRES["tailles_corps_pt"] == sorted(PARAMETRES["tailles_corps_pt"], reverse=True)


# --- Réglages d'image décidés par l'IA (position, taille, cadrage, texte par-dessus) ---

def _uri(largeur=400, hauteur=200):
    flux = io.BytesIO()
    Image.new("RGB", (largeur, hauteur), (10, 120, 200)).save(flux, "PNG")
    return "data:image/png;base64," + base64.b64encode(flux.getvalue()).decode()


def _image(**reglages):
    return {"url": _uri(), "legende": "", **reglages}


def _formes(diapositive):
    image = next(f for f in diapositive.shapes if f.shape_type == 13)
    textes = [f for f in diapositive.shapes if f.has_text_frame and "Point" in f.text_frame.text]
    return image, textes


TEXTE = "- Point un\n- Point deux"


def test_image_sans_reglage_reste_a_droite_comme_avant():
    p, av = _construire([{"titre": "I", "contenu": TEXTE, "image": _image()}])
    image, textes = _formes(p.slides[1])
    assert not av and textes[0].left < image.left and image.left > p.slide_width * 0.4


def test_position_gauche_met_l_image_a_gauche():
    p, av = _construire([{"titre": "I", "contenu": TEXTE, "image": _image(position="gauche")}])
    image, textes = _formes(p.slides[1])
    assert not av and image.left < textes[0].left and not _hors_page(p)


def test_position_haut_et_bas():
    p, _ = _construire([{"titre": "H", "contenu": TEXTE, "image": _image(position="haut")},
                        {"titre": "B", "contenu": TEXTE, "image": _image(position="Bas")}])
    image, textes = _formes(p.slides[1])
    assert image.top < textes[0].top
    image, textes = _formes(p.slides[2])
    assert image.top > textes[0].top and not _hors_page(p)


def test_taille_en_pourcentage_de_la_zone():
    # Image large : sa largeur est celle de la case (30 % de la zone), le texte garde le reste.
    p, _ = _construire([{"titre": "T", "contenu": TEXTE, "image": _image(position="droite", taille="30%")}])
    image, textes = _formes(p.slides[1])
    zone = p.slide_width - 2 * int(PARAMETRES["marge_po"] * 914400)
    assert abs(image.width - zone * 0.30) < zone * 0.01
    assert textes[0].width > zone * 0.6


def test_taille_seule_place_l_image_a_droite():
    p, _ = _construire([{"titre": "T", "contenu": TEXTE, "image": _image(taille=40)}])
    image, textes = _formes(p.slides[1])
    assert image.left > textes[0].left


def test_centre_image_seule_au_milieu():
    p, _ = _construire([{"titre": "C", "image": _image(position="centre", taille=50)}])
    image, _ = _formes(p.slides[1])
    assert abs((image.left + image.width / 2) - p.slide_width / 2) < 20000


def test_cadrage_remplir_rogne_et_entiere_garde_tout():
    carre = {"url": _uri(300, 300)}
    p, _ = _construire([{"titre": "R", "image": {**carre, "position": "droite", "cadrage": "remplir"}},
                        {"titre": "E", "image": {**carre, "position": "droite", "cadrage": "entiere"}}])
    rogne, _ = _formes(p.slides[1])
    entiere, _ = _formes(p.slides[2])
    assert rogne.crop_top > 0 and rogne.crop_bottom > 0
    assert entiere.crop_top == 0 and entiere.crop_left == 0
    assert abs(entiere.width - entiere.height) < 5  # proportions gardées


def test_plein_cadre_avec_titre_et_phrase_sur_voile():
    p, av = _construire([{"titre": "Grand titre", "notes": "n", "image": _image(position="plein", texte_dessus="Une phrase sur l'image")}])
    assert len(p.slides) == 2 and not av
    d = p.slides[1]
    image, _ = _formes(d)
    assert (image.left, image.top, image.width, image.height) == (0, 0, p.slide_width, p.slide_height)
    ordre = [f.name for f in d.shapes]
    assert d.shapes.title.text_frame.text == "Grand titre"
    assert list(d.shapes)[-1].text_frame.text == "Une phrase sur l'image"
    assert list(d.shapes).index(d.shapes.title) > list(d.shapes).index(image)  # titre devant l'image
    assert 'a:alpha' in d.shapes._spTree.xml  # voile transparent
    assert d.notes_slide.notes_text_frame.text == "n"
    assert not _hors_page(p)


def test_plein_cadre_sans_texte_n_a_ni_titre_vide_ni_voile():
    p, _ = _construire([{"image": _image(position="plein")}])
    d = p.slides[1]
    assert d.shapes.title is None and 'a:alpha' not in d.shapes._spTree.xml


def test_plein_cadre_garde_le_texte_sur_la_page_suivante():
    p, _ = _construire([{"titre": "Mix", "contenu": TEXTE, "image": _image(position="plein")}])
    assert len(p.slides) == 3
    assert "Point deux" in "".join(f.text_frame.text for f in p.slides[2].shapes if f.has_text_frame)
    assert "(" not in p.slides[2].shapes.title.text_frame.text  # pas de (2/2) : une seule page de texte


def test_texte_dessus_sans_plein_cadre_pose_un_voile_sur_l_image():
    p, _ = _construire([{"titre": "T", "contenu": TEXTE, "image": _image(position="gauche", texte_dessus="Légende forte")}])
    d = p.slides[1]
    assert "Légende forte" in "".join(f.text_frame.text for f in d.shapes if f.has_text_frame)
    assert 'a:alpha' in d.shapes._spTree.xml and not _hors_page(p)


def test_reglages_inconnus_sont_signales_et_ignores():
    p, av = _construire([{"titre": "X", "contenu": TEXTE,
                          "image": _image(position="diagonale", taille="énorme", cadrage="zigzag")}])
    assert len(av) == 3
    image, textes = _formes(p.slides[1])
    assert image.left > textes[0].left  # place habituelle


def test_trop_de_texte_l_image_reglee_a_sa_propre_page():
    long = "\n".join(f"- Point {i} " + "mot " * 30 for i in range(40))
    p, _ = _construire([{"titre": "L", "contenu": long, "image": _image(position="gauche", taille=50)}])
    derniere, _ = _formes(p.slides[len(p.slides) - 1])
    assert derniere.left < p.slide_width / 2 and not _hors_page(p)
    tout = " ".join(f.text_frame.text for d in p.slides for f in d.shapes if f.has_text_frame)
    assert "Point 39 " in tout


def test_taille_ne_prend_jamais_toute_la_place_du_texte():
    p, _ = _construire([{"titre": "T", "contenu": TEXTE, "image": _image(position="droite", taille=100)}])
    image, textes = _formes(p.slides[1])
    assert textes and textes[0].width > 0.2 * (p.slide_width - 2 * int(PARAMETRES["marge_po"] * 914400))
    assert not _hors_page(p)


# === Thème, mises en page et modèle de l'utilisateur ===

def _roles(presentation):
    return [d.slide_layout.name for d in presentation.slides]


def test_presentation_neuve_a_un_theme_et_de_vraies_mises_en_page():
    presentation, _ = _construire([{"titre": "Partie"}, {"titre": "Points", "contenu": "- a\n- b"}])
    assert theme_pptx.detecter_mode(presentation) == theme_pptx.MODE_CLASSINUS
    assert _roles(presentation) == ["Title Slide", "Section Header", "Title Only"]
    # Le fond et le décor sont dans la mise en page : aucune diapositive n'écrit son propre fond.
    assert all(d._element.cSld.find("{http://schemas.openxmlformats.org/presentationml/2006/main}bg") is None
               for d in presentation.slides)
    assert not _hors_page(presentation)


def test_couleurs_et_polices_suivent_le_theme():
    presentation, _ = _construire([{"titre": "Points", "contenu": "- a"}])
    xml = "".join(etree_texte(f) for d in presentation.slides for f in d.shapes if f.has_text_frame)
    assert "schemeClr" in xml and "+mn-lt" in xml


def etree_texte(forme):
    from lxml import etree
    return etree.tostring(forme._element).decode()


def test_ancienne_presentation_garde_son_dessin():
    from pptx.util import Inches
    p = Presentation()
    p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)
    p.slides.add_slide(p.slide_layouts[5])
    sortie = io.BytesIO()
    p.save(sortie)
    assert theme_pptx.detecter_mode(Presentation(io.BytesIO(sortie.getvalue()))) == theme_pptx.MODE_ANCIEN
    octets, _ = construire_presentation("T", [{"titre": "Suite", "contenu": "- x"}], base=sortie.getvalue())
    assert len(Presentation(io.BytesIO(octets)).slides) == 2


def _modele_simple():
    p = Presentation()
    p.slides.add_slide(p.slide_layouts[1])
    sortie = io.BytesIO()
    p.save(sortie)
    return sortie.getvalue()


def test_modele_utilisateur_est_repris_sans_ses_diapositives():
    octets, _ = construire_presentation("T", [{"titre": "Points", "contenu": "- a"}], "Sous", modele=_modele_simple())
    presentation = Presentation(io.BytesIO(octets))
    assert presentation.slide_width == Presentation().slide_width  # format du modèle conservé
    assert len(presentation.slides) == 2  # couverture + contenu, pas l'exemple du modèle
    assert len(presentation.slide_layouts) == len(Presentation().slide_layouts)
    suite, _ = construire_presentation("T", [{"titre": "Suite", "contenu": "- z"}], base=octets)
    assert len(Presentation(io.BytesIO(suite)).slides) == 3


def test_modele_illisible_donne_une_erreur_claire():
    import pytest
    with pytest.raises(theme_pptx.ErreurModele):
        construire_presentation("T", [{"titre": "a", "contenu": "- x"}], modele=b"pas un fichier")


def test_modele_potx_est_accepte():
    import zipfile
    source = zipfile.ZipFile(io.BytesIO(_modele_simple()))
    sortie = io.BytesIO()
    with zipfile.ZipFile(sortie, "w") as z:
        for nom in source.namelist():
            donnees = source.read(nom)
            if nom == "[Content_Types].xml":
                donnees = donnees.replace(b"presentationml.presentation.main+xml", b"presentationml.template.main+xml")
            z.writestr(nom, donnees)
    octets, _ = construire_presentation("T", [{"titre": "a", "contenu": "- x"}], modele=sortie.getvalue())
    assert len(Presentation(io.BytesIO(octets)).slides) == 2


def test_diapositive_ajoutee_apres_coup_prend_la_mise_en_page_de_contenu():
    from core.modification_fichiers_office import modifier_fichier_office
    octets, _ = construire_presentation("T", [{"titre": "Points", "contenu": "- a"}], "S", COULEURS)
    nouveau, _ = modifier_fichier_office("pptx", octets, [{"action": "ajouter_diapositive", "titre": "Neuve", "contenu": "- x"}])
    assert _roles(Presentation(io.BytesIO(nouveau)))[-1] == "Title and Content"
