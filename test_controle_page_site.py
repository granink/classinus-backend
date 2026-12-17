"""Tests hors ligne du contrôle visuel des sites et de la réduction des images (17/12/2026)."""
import io
import os
import unittest

from PIL import Image

from core import controle_page_site as controle
from core import publication_page_workspace as pub


def image_lourde(mode="RGB") -> bytes:
    sortie = io.BytesIO()
    Image.frombytes(mode, (1400, 900), os.urandom(1400 * 900 * len(mode))).save(sortie, "PNG")
    return sortie.getvalue()


class Fichiers:
    def __init__(self):
        self.contenus = {}

    def write(self, chemin, contenu, **_):
        self.contenus[chemin] = contenu

    def read(self, chemin, format="text", **_):
        return self.contenus[chemin]


class Boite:
    def __init__(self):
        self.files = Fichiers()


class TestImages(unittest.TestCase):
    def test_image_reduite_sous_la_limite(self):
        for mode in ("RGB", "RGBA"):
            reduite = pub.reduire_image(image_lourde(mode), 400_000)
            self.assertIsNotNone(reduite)
            self.assertLessEqual(len(reduite), 400_000)

    def test_fichier_illisible(self):
        self.assertIsNone(pub.reduire_image(b"pas une image", 1000))

    def test_la_page_entiere_tient_dans_un_lien(self):
        from core.partages_visuels import taille_max_code

        octets = image_lourde()
        html = '<html><body><img src="a.png"><img src="b.png"></body></html>'
        code, _, manquants, _, _ = pub.assembler_site_ajuste("index.html", lambda c: html, lambda c: octets)
        self.assertEqual(manquants, [])
        self.assertLessEqual(len(code), taille_max_code())
        self.assertIn("data:image/webp", code)


class TestRefus(unittest.TestCase):
    def test_deux_refus_puis_publication(self):
        boite, rapport = Boite(), {"bloquants": ["débordement"]}
        self.assertEqual([controle.retenir(boite, "index.html", rapport) for _ in range(3)], [True, True, False])

    def test_sans_defaut(self):
        self.assertFalse(controle.retenir(Boite(), "index.html", {"bloquants": []}))

    def test_methode_jointe_une_seule_fois(self):
        boite = Boite()
        self.assertIn("MÉTHODE DE DESIGN", controle.methode_a_joindre(boite))
        self.assertEqual(controle.methode_a_joindre(boite), "")


if __name__ == "__main__":
    unittest.main()
