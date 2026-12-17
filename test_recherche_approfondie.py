"""Recherche approfondie du menu + (17/12/2026) : filtre du catalogue, quota, garde « une seule fois »."""
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SECRET", "test")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "core"))

from core import recherche_approfondie as ra
from core.sources_conversation import CompteurSources


def _catalogue():
    noms = ["tavily_search", "tavily_research", "tavily_extract"]
    return [{"function": {"name": n}} for n in noms], {n: object() for n in noms}


class TestFiltre(unittest.TestCase):
    def test_sans_bouton_l_outil_n_existe_pas(self):
        outils, table = ra.filtrer_catalogue_recherche_approfondie(*_catalogue(), False)
        self.assertNotIn("tavily_research", [o["function"]["name"] for o in outils])
        self.assertNotIn("tavily_research", table)
        self.assertIn("tavily_search", table)

    def test_avec_bouton_l_outil_reste(self):
        outils, table = ra.filtrer_catalogue_recherche_approfondie(*_catalogue(), True)
        self.assertIn("tavily_research", table)

    def test_none_ne_touche_a_rien(self):
        outils, table = ra.filtrer_catalogue_recherche_approfondie(*_catalogue(), None)
        self.assertEqual(len(outils), 3)


class TestQuota(unittest.TestCase):
    def test_email_illimite(self):
        self.assertIsNone(ra.limite_mensuelle("u", "Petitboura26@gmail.com"))

    def test_free_limite_a_deux(self):
        with mock.patch.object(ra, "_palier_de", return_value="free"):
            self.assertEqual(ra.limite_mensuelle("u", "autre@x.com"), 2)

    def test_pro_pas_de_limite_pour_l_instant(self):
        with mock.patch.object(ra, "_palier_de", return_value="pro"):
            self.assertIsNone(ra.limite_mensuelle("u", "autre@x.com"))

    def test_limite_atteinte_refuse(self):
        faux = mock.Mock()
        faux.rpc.return_value.execute.return_value.data = -1
        with mock.patch.object(ra, "supabase", faux), mock.patch.object(ra, "_palier_de", return_value="free"):
            with self.assertRaises(ra.ErreurRechercheApprofondie) as c:
                ra.consommer("u", "autre@x.com")
        self.assertEqual(c.exception.code, "RECHERCHE_APPROFONDIE_LIMITE_ATTEINTE")
        self.assertEqual(c.exception.statut_http, 429)

    def test_sous_la_limite_passe(self):
        faux = mock.Mock()
        faux.rpc.return_value.execute.return_value.data = 1
        with mock.patch.object(ra, "supabase", faux), mock.patch.object(ra, "_palier_de", return_value="free"):
            ra.consommer("u", "autre@x.com")

    def test_base_en_panne_refuse_et_grise(self):
        faux = mock.Mock()
        faux.rpc.side_effect = RuntimeError("panne")
        faux.table.side_effect = RuntimeError("panne")
        with mock.patch.object(ra, "supabase", faux), mock.patch.object(ra, "_palier_de", return_value="free"):
            with self.assertRaises(ra.ErreurRechercheApprofondie) as c:
                ra.consommer("u", "autre@x.com")
            self.assertEqual(c.exception.code, "RECHERCHE_APPROFONDIE_INDISPONIBLE")
            self.assertFalse(ra.statut("u", "autre@x.com")["disponible"])

    def test_visiteur_refuse(self):
        with self.assertRaises(ra.ErreurRechercheApprofondie):
            ra.consommer(None, None)


class TestGarde(unittest.TestCase):
    def test_deuxieme_appel_refuse(self):
        from core.execution_outils import _traiter_appels
        compteur = CompteurSources()
        messages = []
        appel = lambda i: {"id": f"a{i}", "name": "tavily_research", "arguments": "{}"}
        # Le deuxieme appel du meme tour est refuse sans etre execute.
        compteur.recherches_approfondies = 1
        evenements = list(_traiter_appels([appel(2)], messages, {"tavily_research": None}, compteur))
        self.assertTrue(any("déjà lancée" in str(e.get("texte", "")) for e in evenements))
        self.assertEqual(messages[-1]["role"], "tool")
        self.assertIn("deuxième fois", messages[-1]["content"])


if __name__ == "__main__":
    unittest.main()
