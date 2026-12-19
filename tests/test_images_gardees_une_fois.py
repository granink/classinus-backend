"""
Images gardees dans l'historique, de bout en bout (19/12/2026).

Une capture de site (data:image) pese plusieurs centaines de Ko. Plusieurs captures dans un tour
depassaient 5 Mo et la base refusait la reecriture du message. Les captures integrees sont donc
affichees en direct mais jamais ecrites dans le message enregistre (voir core/images_historique.py).
Les images avec une vraie adresse web (recherche, generation) restent gardees, dans le segment qui
sert a l'afficher et dans meta["outils"].
On joue _capturer_reponse sans reseau ni base.
"""

import json
import os
import sys
import unittest

sys.path.append("core")  # comme les autres tests
os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SECRET", "test")

import boucle_agent  # noqa: E402

CAPTURE = [{"titre": "Capture", "url": "data:image/jpeg;base64," + "A" * 5000}]
GALERIE = [{"titre": "Photo", "url": "https://exemple.org/a.jpg", "miniature": "https://exemple.org/a.jpg"}]


def _outil(nom="publier_page"):
    return {
        "type": "outil_resultat",
        "nom_outil": nom,
        "nom_lisible": "Publication",
        "resultat": "Page publiee",
        "action": "publier_page",
    }


def _jouer(evenements):
    meta = {}
    list(boucle_agent._capturer_reponse(iter(evenements), [], meta))
    return meta


class ImagesGardeesUneFois(unittest.TestCase):
    def test_une_capture_integree_n_est_ecrite_nulle_part(self):
        meta = _jouer([_outil(), {"type": "images", "images": CAPTURE}])
        segments_outils = [s for s in meta["segments"] if s["type"] == "outil"]
        self.assertNotIn("images", segments_outils[0])
        self.assertNotIn("images", meta["outils"][0])

    def test_le_poids_ne_contient_pas_la_capture(self):
        meta = _jouer([_outil(), {"type": "images", "images": CAPTURE}])
        self.assertLess(len(json.dumps(meta)), len(CAPTURE[0]["url"]) // 2)

    def test_une_galerie_web_est_gardee_dans_le_segment_et_dans_les_outils(self):
        meta = _jouer([_outil("recherche_image"), {"type": "images", "images": GALERIE}])
        segments_outils = [s for s in meta["segments"] if s["type"] == "outil"]
        self.assertEqual(segments_outils[0]["images"], GALERIE)
        self.assertEqual(meta["outils"][0]["images"], GALERIE)

    def test_chaque_outil_garde_sa_propre_galerie(self):
        autre = [{"titre": "Autre", "url": "https://exemple.org/b.jpg", "miniature": "https://exemple.org/b.jpg"}]
        meta = _jouer([
            _outil("recherche_image"), {"type": "images", "images": GALERIE},
            _outil("generer_image"), {"type": "images", "images": autre},
        ])
        segments_outils = [s for s in meta["segments"] if s["type"] == "outil"]
        self.assertEqual(segments_outils[0]["images"], GALERIE)
        self.assertEqual(segments_outils[1]["images"], autre)
        self.assertEqual(len(meta["outils"]), 2)

    def test_un_melange_ne_garde_que_les_images_web(self):
        meta = _jouer([_outil(), {"type": "images", "images": CAPTURE + GALERIE}])
        segments_outils = [s for s in meta["segments"] if s["type"] == "outil"]
        self.assertEqual(segments_outils[0]["images"], GALERIE)


if __name__ == "__main__":
    unittest.main()
