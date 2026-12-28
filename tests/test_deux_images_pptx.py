"""Deux images sur une même diapositive : ensemble, sans chevauchement."""

import base64
import io

from PIL import Image
from pptx import Presentation

from core.generation_pptx_riche import construire_presentation


def _image(couleur):
    sortie = io.BytesIO()
    Image.new("RGB", (800, 600), couleur).save(sortie, "PNG")
    return "data:image/png;base64," + base64.b64encode(sortie.getvalue()).decode()


def _pages(diapositive):
    octets, _ = construire_presentation("Essai", [diapositive])
    return list(Presentation(io.BytesIO(octets)).slides)[1:]


def _images(page):
    return [f for f in page.shapes if f.shape_type == 13]


def _separees(a, b):
    return a.left + a.width <= b.left or a.top + a.height <= b.top


def test_deux_images_sur_la_meme_diapositive():
    pages = _pages({"titre": "T", "images": [_image("red"), _image("blue")]})
    assert len(pages) == 1
    a, b = _images(pages[0])
    assert _separees(a, b)


def test_texte_court_au_dessus_des_deux_images():
    pages = _pages({"titre": "T", "puces": ["Un", "Deux"], "images": [_image("red"), _image("blue")]})
    assert len(pages) == 1
    assert len(_images(pages[0])) == 2


def test_texte_long_garde_ses_pages_puis_les_images_ensemble():
    puces = [f"Une puce assez longue pour remplir la page numéro {n} de la présentation" for n in range(14)]
    pages = _pages({"titre": "T", "puces": puces, "images": [_image("red"), _image("blue")]})
    assert len(pages) > 1
    assert [len(_images(p)) for p in pages][-1] == 2


def test_haut_et_bas_empilent_les_images():
    pages = _pages({"titre": "T", "images": [{"url": _image("red"), "position": "bas"},
                                             {"url": _image("blue"), "position": "haut"}]})
    a, b = _images(pages[0])
    assert len(pages) == 1 and a.top + a.height <= b.top
