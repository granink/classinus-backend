"""Couverture demandée au modèle choisi quand l'IA du chat n'en envoie pas (core/couverture_secours.py)."""
import json
import unittest
from unittest.mock import patch

from core import couverture_secours as cs

_DESSIN = {"svg": "<svg/>", "motif": "<svg/>"}


class TestCouvertureSecours(unittest.TestCase):
    def test_un_dessin_lisible_est_garde_sans_appel(self):
        with patch.object(cs, "_lisible", return_value=True), patch.object(cs, "ecrire_texte") as ecrire:
            self.assertIs(cs.assurer(_DESSIN, "T", "", [], "modele"), _DESSIN)
        ecrire.assert_not_called()

    def test_sans_dessin_le_modele_choisi_dessine(self):
        with patch.object(cs, "_lisible", side_effect=lambda d: bool(d)), \
                patch.object(cs, "ecrire_texte", return_value="```json\n" + json.dumps(_DESSIN) + "\n```") as ecrire:
            self.assertEqual(cs.assurer(None, "T", "", [{"titre": "A"}], "modele-choisi"), _DESSIN)
        self.assertEqual(ecrire.call_args.args[2], "modele-choisi")

    def test_sans_modele_connu_aucun_modele_impose(self):
        with patch.object(cs, "ecrire_texte") as ecrire:
            self.assertIsNone(cs.assurer(None, "T", "", [], ""))
        ecrire.assert_not_called()

    def test_une_panne_du_modele_ne_casse_pas_la_presentation(self):
        with patch.object(cs, "ecrire_texte", side_effect=RuntimeError("panne")):
            self.assertIsNone(cs.assurer(None, "T", "", [], "modele"))
