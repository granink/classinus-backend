"""Un PowerPoint complet va jusqu'au bout : le message rendu contient le lien, pas une erreur."""
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core"))

from core import outils_generation_documents as o


class LivraisonPowerPoint(unittest.TestCase):
    def test_nouvelle_presentation_livree(self):
        resultat = {"url": "https://exemple/p.pptx", "avertissements": []}
        remplaces = [
            patch.object(o._cartes_styles, "refus_sans_langage", return_value=None),
            patch.object(o._versions_documents, "refus_sans_propositions", return_value=None),
            patch.object(o._couleurs_presentation, "refus_sans_palettes", return_value=None),
            patch.object(o, "_generer_pptx", return_value=resultat),
            patch.object(o._brouillons, "garder_presentation"),
            patch.object(o, "_ranger_versions", return_value="p.pptx"),
            patch.object(o, "_sauvegarder_generation_bibliotheque"),
            patch.object(o, "_creer_cartes"),
            patch.object(o._versions_documents, "marquer_versions"),
            patch.object(o, "_regarder_le_rendu", return_value=""),
        ]
        for r in remplaces:
            r.start()
            self.addCleanup(r.stop)
        texte = o.generer_document_powerpoint(titre="Essai", diapositives=[{"titre": "A", "contenu": "B"}], couleurs={}, ctx=None)
        self.assertIn("https://exemple/p.pptx", texte)
        self.assertNotIn("a échoué", texte)


if __name__ == "__main__":
    unittest.main()
