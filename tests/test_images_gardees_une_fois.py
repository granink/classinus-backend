"""
Captures de site gardees une seule fois dans l'historique (19/12/2026).

Une capture (data:image) pese plusieurs centaines de Ko. Elle etait ecrite dans meta["outils"] ET dans
meta["segments"], ce qui doublait le poids du message et ralentissait la reouverture de la conversation.
On joue _capturer_reponse sans reseau ni base et on verifie que la galerie n'est gardee qu'une fois,
dans le segment qui sert a l'afficher.
"""

import os
import sys
import unittest

sys.path.append("core")  # comme les autres tests
os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SECRET", "test")

import boucle_agent  # noqa: E402

CAPTURE = [{"titre": "Capture", "url": "data:image/jpeg;base64," + "A" * 5000}]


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
    def test_la_galerie_est_dans_le_segment_et_plus_dans_meta_outils(self):
        meta = _jouer([_outil(), {"type": "images", "images": CAPTURE}])
        segments_outils = [s for s in meta["segments"] if s["type"] == "outil"]
        self.assertEqual(segments_outils[0]["images"], CAPTURE)
        self.assertNotIn("images", meta["outils"][0])

    def test_le_poids_n_est_plus_double(self):
        import json
        meta = _jouer([_outil(), {"type": "images", "images": CAPTURE}])
        poids = len(json.dumps(meta))
        # Une seule copie de la capture (environ 5 Ko ici), jamais deux.
        self.assertLess(poids, int(len(CAPTURE[0]["url"]) * 1.5))

    def test_chaque_outil_garde_sa_propre_galerie(self):
        autre = [{"titre": "Sombre", "url": "data:image/jpeg;base64,BBBB"}]
        meta = _jouer([
            _outil(), {"type": "images", "images": CAPTURE},
            _outil("verifier_rendu"), {"type": "images", "images": autre},
        ])
        segments_outils = [s for s in meta["segments"] if s["type"] == "outil"]
        self.assertEqual(segments_outils[0]["images"], CAPTURE)
        self.assertEqual(segments_outils[1]["images"], autre)
        self.assertEqual(len(meta["outils"]), 2)

    def test_une_galerie_de_recherche_reste_affichee_a_la_reouverture(self):
        galerie = [{"titre": "Photo", "url": "https://exemple.org/a.jpg", "miniature": "https://exemple.org/a.jpg"}]
        meta = _jouer([_outil("recherche_image"), {"type": "images", "images": galerie}])
        self.assertEqual([s for s in meta["segments"] if s["type"] == "outil"][0]["images"], galerie)


if __name__ == "__main__":
    unittest.main()
