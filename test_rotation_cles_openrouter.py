"""
Rotation de plusieurs cles OpenRouter et bascule sur un autre modele (12/12/2026, demande de Bourama).
Sans reseau.

On verifie : la lecture des cles par schema de nom, le choix de la cle et sa remise en jeu, la facon de
reconnaitre un refus de la cle (et de ne PAS ecarter une cle pour un refus d'un fournisseur amont),
l'adaptateur qui passe a la cle suivante, la visibilite du modele avec des cles numerotees, puis la
bascule sur un autre modele quand toutes les cles sont epuisees (api/chat.py et core/main.py).
La partie bascule demande les dependances completes du projet et est ignoree si elles manquent.
"""

import os
import sys
import types
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

os.environ.setdefault("SUPABASE_URL", "http://localhost")
os.environ.setdefault("SUPABASE_SECRET", "test")

from core import adaptateur_openrouter  # noqa: E402
from core import fournisseurs_llm  # noqa: E402

NS = types.SimpleNamespace

# Le module de rotation est pris tel que l'adaptateur l'utilise : core/ est importe tantot sous le nom
# "core.x", tantot sous le nom "x", et l'etat des cles ecartees vit dans un seul des deux.
rotation = adaptateur_openrouter.rotation_cles_openrouter

MAINTENANT = 1_800_000_000.0  # un instant fixe, pour ne pas dependre de l'horloge


class FausseErreur(Exception):
    """Une erreur du SDK OpenAI : code HTTP, corps JSON (la partie "error") et en-tetes de la reponse."""

    def __init__(self, statut, corps=None, entetes=None):
        super().__init__(f"erreur {statut}")
        self.status_code = statut
        self.body = corps
        self.response = NS(headers=entetes or {})


def limite_du_compte(reset=None):
    """429 de la plateforme OpenRouter : porte les en-tetes X-RateLimit-*."""
    entetes = {"X-RateLimit-Limit": "50", "X-RateLimit-Remaining": "0"}
    if reset is not None:
        entetes["X-RateLimit-Reset"] = str(reset)
    return FausseErreur(429, {"message": "Rate limit exceeded", "code": 429}, entetes)


def limite_du_fournisseur_amont():
    """429 d'un fournisseur amont (modele gratuit sature) : ni en-tetes X-RateLimit-*, ni rate_limit_exceeded."""
    return FausseErreur(429, {"message": "Provider returned error", "code": 429, "metadata": {"provider_name": "Chutes"}})


class Base(unittest.TestCase):
    def setUp(self):
        rotation.reinitialiser()
        self.addCleanup(rotation.reinitialiser)


class LectureDesCles(Base):
    def test_ordre_trous_et_variable_sans_numero(self):
        env = {"K": "base", "K_2": "b", "K_10": "c", "K_1": "a", "AUTRE": "x", "K_x": "y", "K_3": "   "}
        self.assertEqual(rotation.cles_configurees("K", lire=env.get, environnement=env), ["base", "a", "b", "c"])

    def test_pas_de_variable_sans_numero(self):
        env = {"K_2": "b", "K_1": "a"}
        self.assertEqual(rotation.cles_configurees("K", lire=env.get, environnement=env), ["a", "b"])

    def test_doublons_et_valeurs_vides_ignores(self):
        env = {"K": "a", "K_1": "a", "K_2": "", "K_3": "b"}
        self.assertEqual(rotation.cles_configurees("K", lire=env.get, environnement=env), ["a", "b"])

    def test_nom_proche_non_confondu(self):
        env = {"KEY_1": "a", "K_1_BIS": "b", "K": "c"}
        self.assertEqual(rotation.cles_configurees("K", lire=env.get, environnement=env), ["c"])

    def test_aucune_cle(self):
        self.assertEqual(rotation.cles_configurees("K", lire=lambda nom: None, environnement={}), [])


class ChoixDeLaCle(Base):
    def setUp(self):
        super().setUp()
        parche = patch.dict(os.environ, {"K_1": "a", "K_2": "b", "K_3": "c"})
        parche.start()
        self.addCleanup(parche.stop)

    def test_premiere_cle_d_abord(self):
        self.assertEqual(rotation.prochaine_cle("K", maintenant=MAINTENANT), ("a", 1))

    def test_une_cle_ecartee_n_est_plus_choisie(self):
        rotation.ecarter("a", MAINTENANT + 100)
        self.assertEqual(rotation.prochaine_cle("K", maintenant=MAINTENANT), ("b", 2))
        rotation.ecarter("b", MAINTENANT + 100)
        self.assertEqual(rotation.prochaine_cle("K", maintenant=MAINTENANT), ("c", 3))

    def test_toutes_ecartees(self):
        for cle in ("a", "b", "c"):
            rotation.ecarter(cle, MAINTENANT + 100)
        with self.assertRaises(rotation.ToutesLesClesEpuisees) as contexte:
            rotation.prochaine_cle("K", maintenant=MAINTENANT)
        self.assertTrue(rotation.erreur_cles_epuisees(contexte.exception))

    def test_le_cycle_recommence_a_la_remise_en_jeu(self):
        for cle in ("a", "b", "c"):
            rotation.ecarter(cle, MAINTENANT + 100)
        self.assertEqual(rotation.prochaine_cle("K", maintenant=MAINTENANT + 101), ("a", 1))

    def test_remise_en_jeu_cle_par_cle(self):
        rotation.ecarter("a", MAINTENANT + 100)
        rotation.ecarter("b", MAINTENANT + 500)
        self.assertEqual(rotation.prochaine_cle("K", maintenant=MAINTENANT + 200), ("a", 1))

    def test_cle_invalide_ne_revient_pas(self):
        rotation.ecarter("a", rotation.JAMAIS)
        self.assertEqual(rotation.prochaine_cle("K", maintenant=MAINTENANT + 10**9), ("b", 2))

    def test_ajouter_une_cle_sans_toucher_au_code(self):
        for cle in ("a", "b", "c"):
            rotation.ecarter(cle, MAINTENANT + 100)
        with patch.dict(os.environ, {"K_4": "d"}):
            self.assertEqual(rotation.prochaine_cle("K", maintenant=MAINTENANT), ("d", 4))

    def test_retirer_une_cle_sans_toucher_au_code(self):
        with patch.dict(os.environ):
            del os.environ["K_1"]
            self.assertEqual(rotation.prochaine_cle("K", maintenant=MAINTENANT), ("b", 1))

    def test_aucune_cle_posee(self):
        self.assertIsNone(rotation.prochaine_cle("INCONNUE", maintenant=MAINTENANT))

    def test_prochain_minuit_utc(self):
        minuit = rotation.prochain_minuit_utc(MAINTENANT)
        self.assertGreater(minuit, MAINTENANT)
        self.assertLessEqual(minuit - MAINTENANT, 86400)
        date = datetime.fromtimestamp(minuit, tz=timezone.utc)
        self.assertEqual((date.hour, date.minute, date.second), (0, 0, 0))


class ReconnaitreUnRefusDeLaCle(Base):
    def refus(self, erreur):
        return rotation.refus_de_la_cle(erreur, maintenant=MAINTENANT)

    def test_cle_invalide(self):
        self.assertEqual(self.refus(FausseErreur(401)), rotation.JAMAIS)

    def test_limite_du_compte_avec_remise_a_zero_en_millisecondes(self):
        reset = (MAINTENANT + 3600) * 1000
        self.assertEqual(self.refus(limite_du_compte(reset=int(reset))), MAINTENANT + 3601)

    def test_limite_du_compte_avec_remise_a_zero_en_secondes(self):
        self.assertEqual(self.refus(limite_du_compte(reset=int(MAINTENANT + 60))), MAINTENANT + 61)

    def test_en_tetes_recopies_dans_le_corps(self):
        corps = {"message": "Rate limit exceeded", "code": 429, "metadata": {"headers": {"X-RateLimit-Reset": str(int((MAINTENANT + 90) * 1000))}}}
        self.assertEqual(self.refus(FausseErreur(429, corps)), MAINTENANT + 91)

    def test_limite_du_compte_sans_instant_lisible_prochain_minuit(self):
        self.assertEqual(self.refus(limite_du_compte(reset="pas un nombre")), rotation.prochain_minuit_utc(MAINTENANT))
        self.assertEqual(self.refus(limite_du_compte()), rotation.prochain_minuit_utc(MAINTENANT))

    def test_remise_a_zero_trop_lointaine_ou_passee_ignoree(self):
        minuit = rotation.prochain_minuit_utc(MAINTENANT)
        self.assertEqual(self.refus(limite_du_compte(reset=int(MAINTENANT + 10 * 86400))), minuit)
        self.assertEqual(self.refus(limite_du_compte(reset=int(MAINTENANT - 5))), minuit)

    def test_type_d_erreur_rate_limit_exceeded_sans_fournisseur(self):
        corps = {"message": "Rate limit exceeded", "code": 429, "metadata": {"error_type": "rate_limit_exceeded"}}
        self.assertEqual(self.refus(FausseErreur(429, corps)), rotation.prochain_minuit_utc(MAINTENANT))

    def test_429_d_un_fournisseur_amont_n_ecarte_rien(self):
        self.assertIsNone(self.refus(limite_du_fournisseur_amont()))
        corps = {"message": "x", "code": 429, "metadata": {"error_type": "rate_limit_exceeded", "provider_name": "Chutes"}}
        self.assertIsNone(self.refus(FausseErreur(429, corps)))

    def test_429_sans_aucun_detail_n_ecarte_rien(self):
        self.assertIsNone(self.refus(FausseErreur(429)))

    def test_credits_epuises(self):
        corps = {"message": "Insufficient credits", "code": 402, "metadata": {"limit_source": "openrouter_key_limit"}}
        self.assertEqual(self.refus(FausseErreur(402, corps)), rotation.prochain_minuit_utc(MAINTENANT))
        self.assertEqual(self.refus(FausseErreur(402)), rotation.prochain_minuit_utc(MAINTENANT))

    def test_budget_en_vol_passager_n_ecarte_rien(self):
        corps = {"message": "x", "code": 402, "metadata": {"limit_source": "openrouter_in_flight_budget"}}
        self.assertIsNone(self.refus(FausseErreur(402, corps)))

    def test_corps_imbrique_dans_error(self):
        corps = {"error": {"message": "x", "code": 402, "metadata": {"limit_source": "openrouter_in_flight_budget"}}}
        self.assertIsNone(self.refus(FausseErreur(402, corps)))

    def test_autres_erreurs_n_ecartent_rien(self):
        for statut in (400, 404, 408, 500, 502, 503):
            self.assertIsNone(self.refus(FausseErreur(statut)), statut)
        self.assertIsNone(self.refus(RuntimeError("delai depasse")))

    def test_ecarter_si_refus(self):
        self.assertTrue(rotation.ecarter_si_refus("a", limite_du_compte(), rang=1))
        self.assertFalse(rotation.ecarter_si_refus("b", limite_du_fournisseur_amont(), rang=2))
        with patch.dict(os.environ, {"K_1": "a", "K_2": "b"}):
            self.assertEqual(rotation.prochaine_cle("K"), ("b", 2))


class AdaptateurEnRotation(Base):
    def setUp(self):
        super().setUp()
        parche = patch.dict(os.environ, {"K_1": "a", "K_2": "b", "K_3": "c"})
        parche.start()
        self.addCleanup(parche.stop)
        parche_flux = patch.object(adaptateur_openrouter, "ouvrir_flux_avec_usage", side_effect=lambda creer, args: creer(**args))
        parche_flux.start()
        self.addCleanup(parche_flux.stop)
        self.appels = []

    def client(self, comportements):
        """comportements : cle -> fonction(arguments) qui rend la reponse ou leve l'erreur."""
        def fabrique(cle):
            def creer(**arguments):
                self.appels.append((cle, arguments.get("model")))
                return comportements[cle](arguments)
            return NS(chat=NS(completions=NS(create=creer)))
        return adaptateur_openrouter.ClientOpenRouter(
            fabrique_client=fabrique, variable_cle="K", lire_secret=os.environ.get, adresse="https://exemple.test/v1"
        )

    def appeler(self, client, **plus):
        return client.chat.completions.create(model="openrouter/free", messages=[], **plus)

    @staticmethod
    def reussit(arguments):
        return {"ok": True}

    @staticmethod
    def echoue(erreur):
        def comportement(arguments):
            raise erreur
        return comportement

    def test_passe_a_la_cle_suivante_et_n_y_revient_pas(self):
        client = self.client({"a": self.echoue(limite_du_compte()), "b": self.reussit, "c": self.reussit})
        self.assertEqual(self.appeler(client), {"ok": True})
        self.assertEqual(self.appels, [("a", "openrouter/free"), ("b", "openrouter/free")])
        self.appels.clear()
        self.assertEqual(self.appeler(client), {"ok": True})
        self.assertEqual(self.appels, [("b", "openrouter/free")])

    def test_l_etat_est_partage_entre_les_clients(self):
        self.appeler(self.client({"a": self.echoue(limite_du_compte()), "b": self.reussit, "c": self.reussit}))
        self.appels.clear()
        self.appeler(self.client({"a": self.reussit, "b": self.reussit, "c": self.reussit}))
        self.assertEqual([cle for cle, _ in self.appels], ["b"])

    def test_parcourt_toutes_les_cles_puis_leve(self):
        erreur = limite_du_compte()
        client = self.client({"a": self.echoue(erreur), "b": self.echoue(erreur), "c": self.echoue(erreur)})
        with self.assertRaises(rotation.ToutesLesClesEpuisees):
            self.appeler(client)
        self.assertEqual([cle for cle, _ in self.appels], ["a", "b", "c"])
        self.appels.clear()
        with self.assertRaises(rotation.ToutesLesClesEpuisees):
            self.appeler(client)
        self.assertEqual(self.appels, [], "une cle ecartee ne doit meme plus etre essayee")

    def test_le_cycle_recommence_quand_les_cles_reviennent(self):
        erreur = limite_du_compte()
        client = self.client({"a": self.echoue(erreur), "b": self.echoue(erreur), "c": self.echoue(erreur)})
        with self.assertRaises(rotation.ToutesLesClesEpuisees):
            self.appeler(client)
        rotation.reinitialiser()
        self.appels.clear()
        client = self.client({"a": self.reussit, "b": self.reussit, "c": self.reussit})
        self.assertEqual(self.appeler(client), {"ok": True})
        self.assertEqual([cle for cle, _ in self.appels], ["a"])

    def test_erreur_sans_rapport_avec_la_cle_remonte_et_n_ecarte_rien(self):
        client = self.client({"a": self.echoue(FausseErreur(500)), "b": self.reussit, "c": self.reussit})
        with self.assertRaises(FausseErreur):
            self.appeler(client)
        self.assertEqual([cle for cle, _ in self.appels], ["a"])
        self.appels.clear()
        with self.assertRaises(FausseErreur):
            self.appeler(client)
        self.assertEqual([cle for cle, _ in self.appels], ["a"])

    def test_429_d_un_fournisseur_amont_remonte_et_n_ecarte_rien(self):
        client = self.client({"a": self.echoue(limite_du_fournisseur_amont()), "b": self.reussit, "c": self.reussit})
        with self.assertRaises(FausseErreur):
            self.appeler(client)
        self.assertEqual([cle for cle, _ in self.appels], ["a"])

    def test_cle_invalide_ecartee_pour_de_bon(self):
        client = self.client({"a": self.echoue(FausseErreur(401)), "b": self.reussit, "c": self.reussit})
        self.assertEqual(self.appeler(client), {"ok": True})
        self.assertEqual([cle for cle, _ in self.appels], ["a", "b"])

    def test_aucune_cle_posee(self):
        with patch.dict(os.environ, {}, clear=True):
            client = self.client({})
            with self.assertRaises(rotation.ToutesLesClesEpuisees):
                self.appeler(client)

    def test_avec_effort_la_cle_suivante_rejoue_le_meme_modele(self):
        client = self.client({"a": self.echoue(limite_du_compte()), "b": self.reussit, "c": self.reussit})
        with patch.object(adaptateur_openrouter.modeles_gratuits_openrouter, "candidats", return_value=[("x:free", "low"), ("y:free", "low")]):
            self.assertEqual(self.appeler(client, reasoning_effort="high"), {"ok": True})
        self.assertEqual(self.appels, [("a", "x:free"), ("b", "x:free")])

    def test_avec_effort_plus_de_cle_n_essaie_aucun_autre_modele(self):
        erreur = limite_du_compte()
        client = self.client({"a": self.echoue(erreur), "b": self.echoue(erreur), "c": self.echoue(erreur)})
        with patch.object(adaptateur_openrouter.modeles_gratuits_openrouter, "candidats", return_value=[("x:free", "low"), ("y:free", "low")]):
            with self.assertRaises(rotation.ToutesLesClesEpuisees):
                self.appeler(client, reasoning_effort="high")
        self.assertEqual(self.appels, [("a", "x:free"), ("b", "x:free"), ("c", "x:free")])

    def test_la_cle_n_apparait_pas_dans_les_journaux(self):
        client = self.client({"a": self.echoue(limite_du_compte()), "b": self.reussit, "c": self.reussit})
        with self.assertLogs(level="WARNING") as journal:
            self.appeler(client)
        texte = "\n".join(journal.output)
        self.assertIn("cle n°1", texte)
        self.assertNotRegex(texte, r"\ba\b.*ecartee")


class VisibiliteEtClient(Base):
    def setUp(self):
        super().setUp()
        fournisseurs_llm.reinitialiser_cache_config_modeles()
        parche = patch.object(fournisseurs_llm, "_lire_config_modeles_supabase", return_value=None)
        parche.start()
        self.addCleanup(parche.stop)
        self.addCleanup(fournisseurs_llm.reinitialiser_cache_config_modeles)

    def ids_du_selecteur(self):
        return [m["modele_id"] for m in fournisseurs_llm.modeles_disponibles_pour_agent("deepseek", "essentiel")]

    def test_modele_visible_avec_seulement_des_cles_numerotees(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY_2": "o2"}, clear=True):
            self.assertEqual(fournisseurs_llm.cle_api_du_distributeur("openrouter"), "o2")
            self.assertIn("openrouter/free", self.ids_du_selecteur())

    def test_modele_invisible_sans_aucune_cle(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(fournisseurs_llm.cle_api_du_distributeur("openrouter"))
            self.assertNotIn("openrouter/free", self.ids_du_selecteur())

    def test_variable_sans_numero_toujours_acceptee(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY": "o"}, clear=True):
            self.assertEqual(fournisseurs_llm.cle_api_du_distributeur("openrouter"), "o")
            self.assertIn("openrouter/free", self.ids_du_selecteur())

    def test_modele_reste_visible_meme_si_toutes_les_cles_sont_ecartees(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY_1": "o1"}, clear=True):
            rotation.ecarter("o1", rotation.JAMAIS)
            self.assertIn("openrouter/free", self.ids_du_selecteur())

    def test_les_autres_fournisseurs_ne_lisent_pas_les_cles_numerotees(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY_1": "x"}, clear=True):
            self.assertIsNone(fournisseurs_llm.cle_api_du_distributeur("gpt"))

    def test_client_en_rotation_sur_les_cles_numerotees(self):
        with patch.dict(os.environ, {"OPENROUTER_API_KEY_1": "o1", "OPENROUTER_API_KEY_2": "o2"}, clear=True):
            client = fournisseurs_llm.creer_client_openrouter_avec_adaptateur()
            # Par le nom de la classe : core/ est importe sous deux noms, donc deux classes possibles.
            self.assertEqual(type(client).__name__, "ClientOpenRouter")
            sdk, cle, rang = client._client_courant()
            self.assertEqual((cle, rang), ("o1", 1))
            self.assertEqual(sdk.api_key, "o1")
            # La copie du module de rotation que CE client utilise (voir la remarque sur les deux noms).
            rotation_du_client = sys.modules[type(client).__module__].rotation_cles_openrouter
            self.addCleanup(rotation_du_client.reinitialiser)
            rotation_du_client.ecarter("o1", rotation_du_client.JAMAIS)
            sdk, cle, rang = client._client_courant()
            self.assertEqual((cle, rang), ("o2", 2))
            self.assertEqual(sdk.api_key, "o2")

    def test_pas_de_client_sans_cle(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(fournisseurs_llm.creer_client_openrouter_avec_adaptateur())


module_chat = None
module_main = None


class BasculeSurUnAutreModele(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # api.chat et core/main.py demandent les dependances completes du projet et core/ sur le chemin
        # d'import : on les charge ici, au lancement de ces tests, et non a l'import du fichier, pour ne pas
        # changer sous quels noms ("core.x" ou "x") les autres tests voient les modules. Ignore si elles manquent.
        global module_chat, module_main
        sys.path.append("core")
        cls.addClassCleanup(sys.path.remove, "core")
        try:
            import api.chat as module_chat
            import main as module_main
        except ImportError as erreur:
            raise unittest.SkipTest(f"dependances completes du projet requises : {erreur}")

    @staticmethod
    def epuise(modele="openrouter/free"):
        return iter([{"type": "modele_epuise", "modele": modele}])

    def test_evenements_normaux_inchanges(self):
        evenements = [{"type": "reponse", "texte": "Bonjour"}, {"type": "meta", "message_id_user": 1}]
        sortie = list(module_chat._evenements_avec_bascule(iter(evenements), None, lambda essayes: None))
        self.assertEqual(sortie, evenements)

    def test_rejoue_sur_le_modele_de_repli_sans_montrer_le_signal(self):
        demandes = []

        def choisir(essayes):
            demandes.append(set(essayes))
            return "deepseek-v4-flash"

        lances = []

        def creer(modele):
            lances.append(modele)
            return iter([{"type": "reponse", "texte": f"via {modele}"}])

        sortie = list(module_chat._evenements_avec_bascule(self.epuise(), creer, choisir))
        self.assertEqual(sortie, [{"type": "reponse", "texte": "via deepseek-v4-flash"}])
        self.assertEqual(lances, ["deepseek-v4-flash"])
        self.assertEqual(demandes, [{"openrouter/free"}])

    def test_aucun_modele_de_repli_leve_une_erreur(self):
        with self.assertRaises(RuntimeError):
            list(module_chat._evenements_avec_bascule(self.epuise(), lambda modele: iter([]), lambda essayes: None))

    def test_pas_de_bascule_sans_modele_force(self):
        with self.assertRaises(RuntimeError):
            list(module_chat._evenements_avec_bascule(self.epuise(), None, lambda essayes: "autre"))

    def test_ne_revient_jamais_sur_un_modele_deja_essaye(self):
        demandes = []
        modeles = iter(["m2", "m3"])

        def choisir(essayes):
            demandes.append(set(essayes))
            return next(modeles)

        def creer(modele):
            if modele == "m2":
                return self.epuise("m2")
            return iter([{"type": "reponse", "texte": modele}])

        sortie = list(module_chat._evenements_avec_bascule(self.epuise(), creer, choisir))
        self.assertEqual(sortie, [{"type": "reponse", "texte": "m3"}])
        self.assertEqual(demandes, [{"openrouter/free"}, {"openrouter/free", "m2"}])

    def test_texte_deja_envoye_avant_le_signal_reste_envoye(self):
        def source():
            yield {"type": "statut", "texte": "Je cherche"}
            yield {"type": "modele_epuise", "modele": "openrouter/free"}

        sortie = list(module_chat._evenements_avec_bascule(source(), lambda modele: iter([{"type": "reponse", "texte": "ok"}]), lambda essayes: "m2"))
        self.assertEqual([e["type"] for e in sortie], ["statut", "reponse"])

    def modeles_du_selecteur(self, *ids):
        return [{"modele_id": identifiant} for identifiant in ids]

    def repli(self, modeles, exclus, agent_id="agent-1", reglage="deepseek"):
        with patch.object(module_chat, "lire_reglage_agent", return_value=reglage), \
                patch.object(module_chat, "palier_pour_modeles", return_value="essentiel"), \
                patch.object(module_chat, "modeles_disponibles_pour_agent", return_value=modeles) as liste:
            resultat = module_chat._modele_de_repli(agent_id, exclus, "a@b.c", "u1")
        return resultat, liste

    def test_modele_de_repli_premier_du_selecteur_hors_modeles_exclus(self):
        modeles = self.modeles_du_selecteur("deepseek-v4-flash", "grok-4.7", "openrouter/free")
        resultat, liste = self.repli(modeles, {"openrouter/free"})
        self.assertEqual(resultat, "deepseek-v4-flash")
        liste.assert_called_once_with("deepseek", "essentiel", "a@b.c")

    def test_modele_de_repli_saute_les_modeles_deja_essayes(self):
        modeles = self.modeles_du_selecteur("openrouter/free", "m2", "m3")
        self.assertEqual(self.repli(modeles, {"openrouter/free", "m2"})[0], "m3")

    def test_modele_de_repli_aucun_autre_modele(self):
        self.assertIsNone(self.repli(self.modeles_du_selecteur("openrouter/free"), {"openrouter/free"})[0])
        self.assertIsNone(self.repli([], {"openrouter/free"})[0])

    def test_modele_de_repli_agent_inconnu(self):
        self.assertIsNone(self.repli(self.modeles_du_selecteur("m2"), set(), agent_id=None)[0])
        self.assertIsNone(self.repli(self.modeles_du_selecteur("m2"), set(), reglage=module_chat._REGLAGE_ABSENT)[0])

    def test_signal_dans_main_seulement_si_rien_n_a_ete_produit(self):
        epuisee = rotation.ToutesLesClesEpuisees("toutes ecartees")
        possible = module_main._bascule_de_modele_possible
        self.assertTrue(possible(epuisee, []))
        self.assertFalse(possible(epuisee, ["Bonjour"]))
        self.assertFalse(possible(RuntimeError("autre panne"), []))
        self.assertFalse(possible(FausseErreur(429), []))

    def test_signal_dans_main_pas_apres_un_outil(self):
        epuisee = rotation.ToutesLesClesEpuisees("toutes ecartees")
        possible = module_main._bascule_de_modele_possible
        depart = [{"role": "system", "content": "s"}, {"role": "user", "content": "q"}]
        avant_le_depart = [{"role": "tool", "content": "ancien"}] + depart
        apres_un_outil = depart + [{"role": "assistant", "content": None}, {"role": "tool", "content": "resultat"}]
        self.assertTrue(possible(epuisee, [], depart, len(depart)))
        self.assertTrue(possible(epuisee, [], avant_le_depart, len(avant_le_depart)))
        self.assertFalse(possible(epuisee, [], apres_un_outil, len(depart)))


if __name__ == "__main__":
    unittest.main()
