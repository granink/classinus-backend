"""Place des textes de couverture donnée en unités du dessin au lieu de pourcentages (29/12/2026)."""
from core.couverture_dessinee import _zone

_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900"></svg>'


def test_pixels_du_dessin_convertis_en_pourcentages():
    zone = _zone({"x": 70, "y": 250, "largeur": 560, "hauteur": 160, "taille": 74, "couleur": "{texte}"}, "titre", _SVG)
    assert (zone["x"], zone["largeur"], zone["taille"], zone["couleur"]) == (4.375, 35, 74, "texte")
    assert round(zone["y"], 1) == 27.8 and round(zone["hauteur"], 1) == 17.8


def test_les_pourcentages_restent_tels_quels():
    zone = _zone({"x": 6, "y": 76, "largeur": 55, "hauteur": 14}, "sous_titre", _SVG)
    assert (zone["x"], zone["y"], zone["largeur"], zone["hauteur"]) == (6, 76, 55, 14)
