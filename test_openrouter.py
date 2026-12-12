"""
Verifie le fournisseur OpenRouter et son modele openrouter/free (11/12/2026, demande de Bourama) :
le routeur de modeles gratuits. Sans appel reseau.
"""

import types
import unittest
from unittest.mock import patch

from core import adaptateur_openrouter
from core import clients_outils_llm
from core import efforts_modeles
from core import fournisseurs_llm

NS = types.SimpleNamespace

CLES = {"OPENROUTER_API_KEY": "o"}


class FauxClientOpenRouter:
    def __init__(self):
        self.appels = []
        self.chat = NS(completions=NS(create=self._creer))

    def _creer(self, **arguments):
        self.appels.append(arguments)
        return {"ok": True}


class Base(unittest.TestCase):
    def setUp(self):
        fournisseurs_llm.reinitialiser_cache_config_modeles()
        parche = patch.object(fournisseurs_llm, "_lire_config_modeles_supabase", return_value=None)
        parche.start()
        self.addCleanup(parche.stop)
        self.addCleanup(fournisseurs_llm.reinitialiser_cache_config_modeles)


class Catalogue(Base):
    def test_fournisseur_et_modele_dans_le_repli(self):
        self.assertIn("openrouter", fournisseurs_llm.ORDRE_DISTRIBUTEURS)
        self.assertEqual(fournisseurs_llm.distributeur_pour_modele_id("openrouter/free"), "openrouter")

    def test_openrouter_est_le_dernier_de_la_hierarchie(self):
        self.assertEqual(fournisseurs_llm.ORDRE_DISTRIBUTEURS[-1], "openrouter")

    def test_variable_de_cle(self):
        self.assertEqual(fournisseurs_llm.VARIABLES_CLE_PAR_DISTRIBUTEUR["openrouter"], "OPENROUTER_API_KEY")

    def test_modele_visible_avec_la_cle_pour_un_fournisseur_debloque(self):
        with patch.object(fournisseurs_llm, "get_secret", side_effect=lambda nom: CLES.get(nom)):
            modeles = fournisseurs_llm.modeles_disponibles_pour_agent("deepseek", "essentiel")
        ids = [m["modele_id"] for m in modeles]
        self.assertIn("openrouter/free", ids)

    def test_modele_invisible_sans_la_cle(self):
        with patch.object(fournisseurs_llm, "get_secret", return_value=None):
            modeles = fournisseurs_llm.modeles_disponibles_pour_agent("deepseek", "essentiel")
        self.assertNotIn("openrouter/free", [m["modele_id"] for m in modeles])


class Efforts(Base):
    def test_aucun_effort_pour_le_routeur(self):
        self.assertEqual(efforts_modeles.efforts_pour_modele("openrouter/free"), [])
        self.assertIsNone(efforts_modeles.effort_valide_pour_modele("openrouter/free", "high"))

    def test_distributeur_avec_adaptateur(self):
        self.assertTrue(efforts_modeles.est_modele_avec_adaptateur("openrouter/free"))


class Client(Base):
    def test_effort_jamais_transmis_et_delai_long(self):
        faux = FauxClientOpenRouter()
        client = adaptateur_openrouter.ClientOpenRouter(faux)
        with patch.object(adaptateur_openrouter, "ouvrir_flux_avec_usage", side_effect=lambda creer, args: creer(**args)):
            client.chat.completions.create(model="openrouter/free", messages=[], reasoning_effort="high", timeout=10)
        envoye = faux.appels[0]
        self.assertNotIn("reasoning_effort", envoye)
        self.assertEqual(envoye["model"], "openrouter/free")
        self.assertEqual(envoye["timeout"], adaptateur_openrouter.DELAI_APPEL_FOURNISSEUR_SECONDES)

    def test_client_avec_outils_avec_la_cle(self):
        with patch.object(fournisseurs_llm, "get_secret", side_effect=lambda nom: CLES.get(nom)):
            self.assertTrue(clients_outils_llm.modele_a_des_outils("openrouter/free"))
            client = clients_outils_llm.client_avec_outils("openrouter/free")
        self.assertIsInstance(client, adaptateur_openrouter.ClientOpenRouter)

    def test_pas_de_client_sans_la_cle(self):
        with patch.object(fournisseurs_llm, "get_secret", return_value=None):
            self.assertFalse(clients_outils_llm.modele_a_des_outils("openrouter/free"))
            self.assertIsNone(clients_outils_llm.client_avec_outils("openrouter/free"))

    def test_adresse_par_defaut_et_reglable(self):
        with patch.object(fournisseurs_llm, "get_secret", return_value=None):
            self.assertEqual(fournisseurs_llm.adresse_openrouter(), "https://openrouter.ai/api/v1")
        with patch.object(fournisseurs_llm, "get_secret", side_effect=lambda nom: "https://exemple.test/v1" if nom == "OPENROUTER_BASE_URL" else None):
            self.assertEqual(fournisseurs_llm.adresse_openrouter(), "https://exemple.test/v1")

    def test_flux_texte_seul_remonte_reflexion_et_contenu(self):
        morceaux = [
            NS(choices=[NS(delta=NS(reasoning="je pense", content=None))]),
            NS(choices=[NS(delta=NS(reasoning=None, content="Bonjour"))]),
            NS(choices=[]),
        ]
        faux = FauxClientOpenRouter()
        faux._creer = lambda **a: iter(morceaux)
        faux.chat = NS(completions=NS(create=faux._creer))
        with patch.object(fournisseurs_llm, "creer_client_openrouter_avec_adaptateur", return_value=faux):
            sortie = list(fournisseurs_llm._stream_openrouter("openrouter/free", "sys", [{"role": "user", "content": "salut"}]))
        self.assertEqual(sortie, [{"type": "raisonnement", "texte": "je pense"}, "Bonjour"])


if __name__ == "__main__":
    unittest.main()
