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
from core import modeles_gratuits_openrouter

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
    def test_tous_les_efforts_proposes(self):
        self.assertEqual(efforts_modeles.efforts_pour_modele("openrouter/free"), list(efforts_modeles.ORDRE_EFFORTS))
        self.assertEqual(efforts_modeles.effort_valide_pour_modele("openrouter/free", None), "low")

    def test_niveau_en_dessous(self):
        modele = {"id": "a:free", "reasoning": {"supported_efforts": ["xhigh", "medium", "low"], "mandatory": True}}
        choisir = modeles_gratuits_openrouter.effort_pour
        self.assertEqual(choisir(modele, "high")[1], "medium")
        self.assertEqual(choisir(modele, "medium")[1], "medium")
        self.assertEqual(choisir(modele, "none")[1], "low")

    def test_modele_avec_le_bon_effort_en_premier(self):
        catalogue = [
            {"id": "bas:free", "reasoning": {"supported_efforts": ["low"], "mandatory": True}},
            {"id": "juste:free", "reasoning": {"supported_efforts": ["high"], "mandatory": True}},
            {"id": "content-safety:free"},
        ]
        with patch.object(modeles_gratuits_openrouter, "catalogue_gratuit", return_value=catalogue):
            liste = modeles_gratuits_openrouter.candidats("x", "high")
        self.assertEqual(liste, [("juste:free", "high"), ("bas:free", "low")])

    def test_modeles_qui_ne_discutent_pas_sont_ecartes(self):
        catalogue = [
            {"id": "perplexity/decider-v1.3:free", "name": "Perplexity: Decider V1.3 (free)"},
            {"id": "perplexity/decider-flash-v1.3:free", "name": "Perplexity: Decider Flash V1.3 (free)"},
            {"id": "scaledown/toolcall:free", "name": "ScaleDown: Toolcall (free)"},
            {"id": "autre/modele:free", "name": "Autre: Toolcall Pro (free)"},
            {"id": "google/gemma-4-31b-it:free", "name": "Google: Gemma 4 31B (free)"},
        ]
        with patch.object(modeles_gratuits_openrouter, "catalogue_gratuit", return_value=catalogue):
            liste = modeles_gratuits_openrouter.candidats("x", "high")
        self.assertEqual([m for m, _ in liste], ["google/gemma-4-31b-it:free"])

    def test_sans_effort_aucun_effort_envoye_et_les_memes_exclusions(self):
        catalogue = [
            {"id": "perplexity/decider-v1.3:free"},
            {"id": "a:free", "reasoning": {"supported_efforts": ["high"], "mandatory": True}},
            {"id": "b:free"},
        ]
        with patch.object(modeles_gratuits_openrouter, "catalogue_gratuit", return_value=catalogue):
            liste = modeles_gratuits_openrouter.candidats("x", None)
        self.assertEqual(sorted(liste), [("a:free", None), ("b:free", None)])

    def test_mots_exclus_en_plus_par_variable_d_environnement(self):
        catalogue = [{"id": "x/robot-classeur:free"}, {"id": "y/causeur:free"}]
        with patch.dict("os.environ", {"OPENROUTER_MOTS_EXCLUS": " Classeur , "}), \
                patch.object(modeles_gratuits_openrouter, "catalogue_gratuit", return_value=catalogue):
            liste = modeles_gratuits_openrouter.candidats("x", None)
        self.assertEqual(liste, [("y/causeur:free", None)])

    def test_distributeur_avec_adaptateur(self):
        self.assertTrue(efforts_modeles.est_modele_avec_adaptateur("openrouter/free"))


class Client(Base):
    def test_modele_suivant_puis_routeur(self):
        faux = FauxClientOpenRouter()
        faux.base_url = "https://exemple.test/v1"

        def creer(**arguments):
            faux.appels.append(arguments)
            if arguments["model"] != "openrouter/free":
                raise RuntimeError("limite atteinte")
            return {"ok": True}

        faux.chat = NS(completions=NS(create=creer))
        client = adaptateur_openrouter.ClientOpenRouter(faux)
        with patch.object(adaptateur_openrouter, "ouvrir_flux_avec_usage", side_effect=lambda creer, args: creer(**args)), \
                patch.object(adaptateur_openrouter.modeles_gratuits_openrouter, "candidats", return_value=[("a:free", "low")]):
            client.chat.completions.create(model="openrouter/free", messages=[], reasoning_effort="high", timeout=10)
        self.assertEqual([a["model"] for a in faux.appels], ["a:free", "openrouter/free"])
        self.assertEqual(faux.appels[0]["extra_body"], {"reasoning": {"effort": "low"}})
        self.assertEqual(faux.appels[1]["extra_body"], {"reasoning": {"effort": "high"}})
        self.assertNotIn("reasoning_effort", faux.appels[1])
        self.assertEqual(faux.appels[1]["timeout"], adaptateur_openrouter.DELAI_APPEL_FOURNISSEUR_SECONDES)

    def test_sans_effort_le_modele_est_choisi_par_nous_pas_par_le_routeur(self):
        faux = FauxClientOpenRouter()
        faux.base_url = "https://exemple.test/v1"
        faux.chat = NS(completions=NS(create=lambda **a: faux.appels.append(a) or {"ok": True}))
        client = adaptateur_openrouter.ClientOpenRouter(faux)
        with patch.object(adaptateur_openrouter, "ouvrir_flux_avec_usage", side_effect=lambda creer, args: creer(**args)), \
                patch.object(adaptateur_openrouter.modeles_gratuits_openrouter, "candidats", return_value=[("a:free", None)]):
            client.chat.completions.create(model="openrouter/free", messages=[], timeout=10)
        self.assertEqual([a["model"] for a in faux.appels], ["a:free"])
        self.assertNotIn("extra_body", faux.appels[0])

    def test_catalogue_illisible_retour_au_routeur(self):
        faux = FauxClientOpenRouter()
        faux.base_url = "https://exemple.test/v1"
        faux.chat = NS(completions=NS(create=lambda **a: faux.appels.append(a) or {"ok": True}))
        client = adaptateur_openrouter.ClientOpenRouter(faux)
        with patch.object(adaptateur_openrouter, "ouvrir_flux_avec_usage", side_effect=lambda creer, args: creer(**args)), \
                patch.object(adaptateur_openrouter.modeles_gratuits_openrouter, "candidats", return_value=[]):
            client.chat.completions.create(model="openrouter/free", messages=[], timeout=10)
        self.assertEqual([a["model"] for a in faux.appels], ["openrouter/free"])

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
