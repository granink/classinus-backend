"""Recherche de dessins Iconoforge : classement, adresses, licence et catalogue absent."""
import time

import core.recherche_iconoforge as ico
from core.image_svg import en_png

_CATALOGUE = {"images": [
    {"id": "pomme", "v": 2, "t": {"fr": "Une pomme", "en": "An apple"}, "m": {"fr": ["fruit"]}, "l": "CC0-1.0"},
    {"id": "panier", "v": 1, "t": ["Panier", "Basket"], "m": ["pommes", "marché"], "l": "CC-BY-4.0"},
]}


def _charger():
    ico._etat.update(images=ico._preparer(_CATALOGUE), lu_le=time.monotonic(), en_cours=False)


def test_titre_avant_mot_cle_et_licence():
    _charger()
    resultats = ico.chercher_dessins("un dessin de pommes")
    assert [r["titre"] for r in resultats] == ["Une pomme", "Panier"]
    assert resultats[0]["url"].endswith("/images/pomme/2.svg")
    assert resultats[0]["credit"] == ""
    assert resultats[1]["credit"] == "Iconoforge, CC-BY-4.0"


def test_rien_ne_correspond():
    _charger()
    assert ico.chercher_dessins("locomotive") == []


def test_une_image_ordinaire_reste_intacte():
    assert en_png(b"\x89PNG\r\n\x1a\nabc") == b"\x89PNG\r\n\x1a\nabc"
