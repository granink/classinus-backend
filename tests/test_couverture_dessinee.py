"""Couverture dessinée par le modèle et motif repris sur les pages (core/couverture_dessinee.py)."""
import io
import unittest

from pptx import Presentation

from core.generation_pptx_riche import construire_presentation

try:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        pw.chromium.launch().close()
    NAVIGATEUR = True
except Exception:  # pas de navigateur sur cette machine
    import logging

    logging.info("Chromium absent : tests de la couverture dessinée ignorés.", exc_info=True)
    NAVIGATEUR = False

_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"><circle cx="50" cy="50" r="40" fill="{{principale}}"/></svg>'
_DESSIN = {"svg": _SVG.format(w=1600, h=900), "motif": _SVG.format(w=100, h=100), "mot": {"texte": "pluie"}}
_COULEURS = {"fond": "FFFFFF", "texte": "111111", "principale": "14365C", "accent": "D9472B", "couverture": "F2C94C"}


def _formes(diapositive, nom):
    return [f for f in diapositive.shapes if f.name == nom]


@unittest.skipUnless(NAVIGATEUR, "Chromium indisponible")
class CouvertureDessinee(unittest.TestCase):
    def construire(self, langage="classique", base=None, dessin=_DESSIN):
        diapos = [{"titre": "Un titre assez long pour occuper toute la largeur de la page", "puces": ["a", "b"]},
                  {"titre": "Partie deux"}]
        return construire_presentation("D'où vient la pluie ?", diapos, "Sciences", _COULEURS, langage=langage,
                                       base=base, couverture_dessin=dessin)

    def test_couverture_et_motif(self):
        for langage in ("classique", "moderne", "epure", "affiche", "rapport"):
            with self.subTest(langage=langage):
                octets, avertissements = self.construire(langage)
                self.assertFalse([a for a in avertissements if "dessin" in a.lower()])
                pages = list(Presentation(io.BytesIO(octets)).slides)
                self.assertTrue(_formes(pages[0], "classinus_couverture"))
                self.assertIn("pluie", [f.text_frame.text for f in pages[0].shapes if f.has_text_frame])
                self.assertEqual(pages[0].shapes.title.text, "D'où vient la pluie\u00a0?")
                motif = _formes(pages[1], "classinus_motif")[0]
                titre = pages[1].shapes.title
                self.assertLessEqual(titre.left + titre.width, motif.left)

    def test_la_suite_garde_le_motif(self):
        octets, _ = self.construire()
        suite, _ = self.construire(base=octets, dessin=None)
        pages = list(Presentation(io.BytesIO(suite)).slides)
        self.assertTrue(_formes(pages[-2], "classinus_motif"))

    def test_dessin_illisible_signale(self):
        octets, avertissements = self.construire(dessin={"svg": "<svg"})
        self.assertTrue([a for a in avertissements if "couverture" in a])
        self.assertFalse(_formes(Presentation(io.BytesIO(octets)).slides[0], "classinus_couverture"))


if __name__ == "__main__":
    unittest.main()
