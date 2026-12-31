"""Les passerelles gratuites répondent sous les deux noms du module (31/12/2026, KeyError 'kilo')."""
import importlib
import os
import sys
import unittest

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "core"))


class TestStreamersPasserelles(unittest.TestCase):
    def test_presents_sous_les_deux_noms(self):
        for nom in ("fournisseurs_llm", "core.fournisseurs_llm"):
            table = importlib.import_module(nom)._STREAMERS_PAR_DISTRIBUTEUR
            for distributeur in ("kilo", "zai_gratuit"):
                self.assertIn(distributeur, table, f"{distributeur} absent de {nom}")


if __name__ == "__main__":
    unittest.main()
