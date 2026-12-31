"""Sources d'un chapitre de long document : recherche, consigne, images inventées retirées."""
import unittest
from unittest import mock

from core import document_long_sources as sources


def _etat():
    return {"id": "x", "titre": "Guide", "langue": "fr", "format": "word", "brief": "", "source": "",
            "chapitres": [{"titre": "Statuts", "texte": ""}]}


class Sources(unittest.TestCase):
    def test_recherche_consigne_et_filtre_des_images(self):
        etat = _etat()
        image = {"titre": "Atelier", "url": "https://ex.org/a.jpg"}
        page = {"titre": "Loi", "url": "https://ex.org/loi", "extrait": "SUARL"}
        with mock.patch.object(sources._memoire, "active", return_value=True), \
                mock.patch.object(sources._memoire, "modele_resume", return_value="m"), \
                mock.patch.object(sources._memoire, "appeler_modele", return_value='{"web": ["statuts"], "images": ["atelier"]}'), \
                mock.patch.object(sources, "_chercher_web", return_value=[page]), \
                mock.patch.object(sources, "_chercher_images", return_value=[image]):
            sources.preparer(etat, 0)
        chapitre = etat["chapitres"][0]
        texte = "\n".join(sources.en_texte(chapitre))
        self.assertIn("https://ex.org/loi", texte)
        self.assertIn("https://ex.org/a.jpg", texte)
        rendu = sources.sans_images_inventees("![a](https://ex.org/a.jpg) ![b](https://faux.org/b.jpg)", etat, chapitre)
        self.assertIn("ex.org/a.jpg", rendu)
        self.assertNotIn("faux.org", rendu)

    def test_un_echec_n_arrete_rien(self):
        etat = _etat()
        with mock.patch.object(sources._memoire, "active", return_value=True), \
                mock.patch.object(sources._memoire, "modele_resume", return_value="m"), \
                mock.patch.object(sources._memoire, "appeler_modele", side_effect=RuntimeError("panne")):
            sources.preparer(etat, 0)
        self.assertEqual(sources.en_texte(etat["chapitres"][0]), [])


if __name__ == "__main__":
    unittest.main()
