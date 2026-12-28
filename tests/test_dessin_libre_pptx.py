"""PowerPoint : jamais de structure brute à l'écran, cycle en flèches courbes, illustrations dessinées."""
import io
import unittest

from pptx import Presentation

import conftest  # noqa: F401
from core.generation_pptx_riche import construire_presentation

BLOCS = [{"titre": "Chauffage", "texte": "Le soleil chauffe la mer."}, {"titre": "Montée", "texte": "La vapeur monte."}]


def _diapo(donnees: dict, langage: str = "classique"):
    octets, avertissements = construire_presentation("Essai", [donnees], langage=langage)
    return Presentation(io.BytesIO(octets)).slides[1], avertissements


def _texte(diapositive) -> str:
    return "\n".join(f.text_frame.text for f in diapositive.shapes if f.has_text_frame)


class DessinLibreTest(unittest.TestCase):
    def test_liste_de_blocs_jamais_affichee_brute(self):
        for donnees in ({"contenu": BLOCS}, {"contenu": str(BLOCS)}, {"puces": BLOCS}):
            texte = _texte(_diapo({"titre": "T", **donnees})[0])
            self.assertIn("Chauffage : Le soleil chauffe la mer.", texte)
            self.assertNotIn("{", texte)
            self.assertNotIn("texte'", texte)

    def test_cycle_en_fleches_courbes(self):
        etapes = ["Évaporation", "Condensation", "Pluie", "Retour"]
        for langage in ("classique", "affiche", "rapport"):
            diapositive, _ = _diapo({"titre": "Cycle", "schema": {"type": "cycle", "etapes": etapes}}, langage)
            fleches = [f for f in diapositive.shapes if f.name == "classinus_schema_fleche"]
            self.assertEqual(len(fleches), 4)
            for fleche in fleches:
                self.assertGreater(len(fleche._element.findall(".//{*}lnTo")), 5)

    def test_dessin_pose_des_formes_et_signale_les_inconnues(self):
        elements = [{"forme": "nuage", "x": 10, "y": 0, "largeur": 20, "hauteur": 20, "couleur": "B8C9D6"},
                    {"forme": "fleche", "de": [10, 80], "vers": [20, 25], "courbure": 30},
                    {"forme": "dragon"}]
        diapositive, avertissements = _diapo({"titre": "Scène", "dessin": {"elements": elements}})
        noms = [f.name for f in diapositive.shapes]
        self.assertIn("classinus_dessin_nuage", noms)
        self.assertIn("classinus_dessin_fleche", noms)
        self.assertTrue(any("inconnues" in a for a in avertissements))


if __name__ == "__main__":
    unittest.main()


def test_rappel_illustration_seulement_sans_visuel():
    from core.dessin_libre_pptx import rappel_illustration

    assert "dessin" in rappel_illustration([{"titre": "Le cycle", "schema": {"type": "cycle"}}])
    assert "rechercher_image" in rappel_illustration([{"dessin": {"elements": [{"forme": "soleil"}]}}])
    assert rappel_illustration([{"image": {"url": "https://exemple.org/a.png"}}]) == ""
