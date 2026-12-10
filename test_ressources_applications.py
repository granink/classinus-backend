"""
Ressources de nos applications connectées (10/12/2026).

Le panneau « / » et le menu + ne chargeaient que les ressources des connecteurs personnalisés. Maintenant
les applications de la plateforme (GitHub, Notion, Vercel, Railway, Supabase...) sont lues aussi : deux
routes pour l'interface et deux outils pour le modèle, ajoutés seulement aux serveurs qui déclarent des
ressources. Sans réseau ni base.
"""

import asyncio
import os
import sys
import unittest
from unittest.mock import AsyncMock, patch

os.environ.setdefault("SUPABASE_URL", "https://x.supabase.co")
os.environ.setdefault("SUPABASE_SECRET", "dummy")

RACINE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "core"))

from fastapi import HTTPException
from mcp import types

from connexions import ressources_applications as ra
from core import mcp_tools
from registre_outils import SERVEURS_MCP, est_outil_sensible_serveur_personnel

URL = "https://mcp.vercel.com"


def _capacites(ressources=True):
    return types.InitializeResult(
        protocol_version="2025-06-18",
        capabilities=types.ServerCapabilities(resources=types.ResourcesCapability() if ressources else None),
        server_info=types.Implementation(name="faux", version="1"),
    )


class _Isolation(unittest.TestCase):
    def setUp(self):
        for table in (ra._CACHE_LISTES, ra._CACHE_ECHECS, ra._CAPACITES_PAR_URL):
            garde = patch.dict(table, clear=True)
            garde.start()
            self.addCleanup(garde.stop)


class TestApplicationsConnues(_Isolation):
    def test_une_application_du_registre_est_reconnue(self):
        for nom in ("github", "notion", "vercel_mcp", "railway_mcp", "supabase_mcp"):
            self.assertIsNotNone(ra.serveur_application(nom), nom)

    def test_les_serveurs_internes_et_les_noms_inventes_ne_donnent_rien(self):
        for nom in ("generation", "execution_code", "navigateur", "video", "tavily", "diagnostic_classtech", "inconnu", "", None):
            self.assertIsNone(ra.serveur_application(nom), nom)

    def test_chaque_exclusion_existe_encore_dans_le_registre_ou_est_documentee(self):
        # Une exclusion qui ne correspond plus à aucun serveur est un oubli de nettoyage.
        noms = {s["nom"] for s in SERVEURS_MCP}
        self.assertTrue(ra.SERVEURS_SANS_RESSOURCES_APPLICATION & noms)


class TestCapacites(_Isolation):
    def test_ressources_declarees_sont_retenues(self):
        ra.noter_capacite_ressources(URL, _capacites(True))
        self.assertTrue(ra.application_a_des_ressources(URL))

    def test_serveur_sans_ressources(self):
        ra.noter_capacite_ressources(URL, _capacites(False))
        self.assertFalse(ra.application_a_des_ressources(URL))

    def test_serveur_jamais_decouvert(self):
        self.assertFalse(ra.application_a_des_ressources("https://autre.example.com"))

    def test_objet_inattendu_ne_leve_pas(self):
        ra.noter_capacite_ressources(URL, None)
        ra.noter_capacite_ressources(URL, object())
        self.assertFalse(ra.application_a_des_ressources(URL))


class TestOutilsDuModele(_Isolation):
    def test_aucun_outil_sans_ressources_declarees(self):
        self.assertEqual(mcp_tools._outils_ressources_application("vercel_mcp", URL, {}, "vercel_", {}), [])

    def test_deux_outils_avec_le_prefixe_de_l_application(self):
        ra.noter_capacite_ressources(URL, _capacites(True))
        resultat = mcp_tools._outils_ressources_application("vercel_mcp", URL, {"Authorization": "Bearer x"}, "vercel_", {})
        noms = [nom for _, nom, _ in resultat]
        self.assertEqual(noms, ["vercel_lister_ressources", "vercel_lire_ressource"])
        marqueurs = [route["nom_reel"] for _, _, route in resultat]
        self.assertEqual(marqueurs, ["__classinus_lister_ressources", "__classinus_lire_ressource"])
        for outil, nom, route in resultat:
            self.assertEqual(outil["function"]["name"], nom)
            self.assertTrue(route["ressource_application"])
            self.assertEqual(route["url"], URL)

    def test_application_sans_prefixe_prend_son_nom(self):
        ra.noter_capacite_ressources("https://mcp.notion.com/mcp", _capacites(True))
        resultat = mcp_tools._outils_ressources_application("notion", "https://mcp.notion.com/mcp", {}, "", {})
        self.assertEqual([n for _, n, _ in resultat], ["notion_lister_ressources", "notion_lire_ressource"])

    def test_pas_de_prompts_seulement_les_ressources(self):
        ra.noter_capacite_ressources(URL, _capacites(True))
        resultat = mcp_tools._outils_ressources_application("vercel_mcp", URL, {}, "vercel_", {})
        self.assertEqual(len(resultat), 2)

    def test_un_outil_du_meme_nom_deja_present_n_est_pas_ecrase(self):
        ra.noter_capacite_ressources(URL, _capacites(True))
        existant = {"vercel_lire_ressource": {"url": "autre"}}
        resultat = mcp_tools._outils_ressources_application("vercel_mcp", URL, {}, "vercel_", existant)
        self.assertEqual([n for _, n, _ in resultat], ["vercel_lister_ressources"])

    def test_serveur_interne_jamais_propose(self):
        ra.noter_capacite_ressources("http://localhost:8000/mcp/generation", _capacites(True))
        self.assertEqual(
            mcp_tools._outils_ressources_application("generation", "http://localhost:8000/mcp/generation", {}, "", {}), []
        )

    def test_ces_outils_de_lecture_ne_demandent_pas_de_confirmation(self):
        for prefixe in ("vercel_", "railway_", "supabase_", "gmail_", "cloudflare_", "render_"):
            for nom in ("lister_ressources", "lire_ressource"):
                self.assertFalse(est_outil_sensible_serveur_personnel(prefixe + nom), prefixe + nom)

    def test_le_schema_de_lecture_exige_l_adresse(self):
        ra.noter_capacite_ressources(URL, _capacites(True))
        resultat = mcp_tools._outils_ressources_application("vercel_mcp", URL, {}, "vercel_", {})
        lire = next(o for o, n, _ in resultat if n.endswith("lire_ressource"))
        self.assertIn("uri", lire["function"]["parameters"]["required"])


class TestRoutes(_Isolation):
    def _serveur_connecte(self, en_tetes=None):
        return patch.object(ra, "_adresse_et_en_tetes", return_value=(URL, {"Authorization": "Bearer a"} if en_tetes is None else en_tetes))

    def test_application_inconnue_donne_404(self):
        with self.assertRaises(HTTPException) as cm:
            ra.lister_ressources_application_pour("inconnue", "u1")
        self.assertEqual(cm.exception.status_code, 404)
        self.assertEqual(cm.exception.detail["code"], "APPLICATION_INCONNUE")

    def test_application_non_connectee_donne_409(self):
        with patch.object(ra, "_adresse_et_en_tetes", return_value=(URL, None)):
            with self.assertRaises(HTTPException) as cm:
                ra.lister_ressources_application_pour("vercel_mcp", "u1")
        self.assertEqual(cm.exception.status_code, 409)
        self.assertEqual(cm.exception.detail["code"], "APPLICATION_NON_CONNECTEE")

    def test_liste_rendue_puis_gardee(self):
        lignes = [{"uri": "doc://a", "nom": "A", "description": "", "mime": ""}]
        faux = AsyncMock(return_value=(lignes, False))
        with self._serveur_connecte(), patch.object(ra, "_lister_async", faux):
            premiere = ra.lister_ressources_application_pour("vercel_mcp", "u1")
            seconde = ra.lister_ressources_application_pour("vercel_mcp", "u1")
        self.assertEqual(premiere, {"ressources": lignes, "tronque": False})
        self.assertEqual(seconde, premiere)
        self.assertEqual(faux.await_count, 1)

    def test_la_liste_d_une_personne_n_est_jamais_servie_a_une_autre(self):
        faux = AsyncMock(return_value=([], False))
        with self._serveur_connecte(), patch.object(ra, "_lister_async", faux):
            ra.lister_ressources_application_pour("vercel_mcp", "u1")
            ra.lister_ressources_application_pour("vercel_mcp", "u2")
        self.assertEqual(faux.await_count, 2)

    def test_un_autre_compte_connecte_ne_reutilise_pas_l_ancienne_liste(self):
        faux = AsyncMock(return_value=([], False))
        with patch.object(ra, "_lister_async", faux):
            with self._serveur_connecte({"Authorization": "Bearer ancien"}):
                ra.lister_ressources_application_pour("vercel_mcp", "u1")
            with self._serveur_connecte({"Authorization": "Bearer nouveau"}):
                ra.lister_ressources_application_pour("vercel_mcp", "u1")
        self.assertEqual(faux.await_count, 2)

    def test_echec_serveur_donne_502_et_n_est_pas_rappele_tout_de_suite(self):
        faux = AsyncMock(side_effect=RuntimeError("panne"))
        with self._serveur_connecte(), patch.object(ra, "_lister_async", faux):
            for _ in range(2):
                with self.assertRaises(HTTPException) as cm:
                    ra.lister_ressources_application_pour("vercel_mcp", "u1")
                self.assertEqual(cm.exception.status_code, 502)
                self.assertEqual(cm.exception.detail["code"], "APPLICATION_RESSOURCES_ECHEC")
        self.assertEqual(faux.await_count, 1)

    def test_groupe_d_erreurs_mcp_est_aussi_gere(self):
        faux = AsyncMock(side_effect=BaseExceptionGroup("tâches", [RuntimeError("a")]))
        with self._serveur_connecte(), patch.object(ra, "_lister_async", faux):
            with self.assertRaises(HTTPException) as cm:
                ra.lister_ressources_application_pour("vercel_mcp", "u1")
        self.assertEqual(cm.exception.status_code, 502)

    def test_lecture_d_une_ressource(self):
        faux = AsyncMock(return_value="contenu")
        with self._serveur_connecte(), patch.object(ra, "_lire_async", faux):
            self.assertEqual(ra.lire_ressource_application_pour("vercel_mcp", "u1", " doc://a "), "contenu")
        faux.assert_awaited_once_with(URL, {"Authorization": "Bearer a"}, "doc://a")

    def test_lecture_sans_adresse_donne_400(self):
        with self._serveur_connecte():
            with self.assertRaises(HTTPException) as cm:
                ra.lire_ressource_application_pour("vercel_mcp", "u1", "  ")
        self.assertEqual(cm.exception.status_code, 400)

    def test_lecture_en_echec_donne_502(self):
        faux = AsyncMock(side_effect=RuntimeError("panne"))
        with self._serveur_connecte(), patch.object(ra, "_lire_async", faux):
            with self.assertRaises(HTTPException) as cm:
                ra.lire_ressource_application_pour("vercel_mcp", "u1", "doc://a")
        self.assertEqual(cm.exception.detail["code"], "APPLICATION_RESSOURCE_ECHEC")


class TestExecutionParLeModele(_Isolation):
    def test_la_route_d_une_application_passe_par_l_appel_dedie(self):
        route = {"url": URL, "headers": {"Authorization": "Bearer a"}, "nom_reel": "__classinus_lire_ressource", "ressource_application": True}
        faux = AsyncMock(return_value="texte lu")
        with patch("connexions.ressources_applications.appeler_outil_ressource_application_async", faux):
            resultat = mcp_tools.appeler_outil("vercel_lire_ressource", {"uri": "doc://a"}, {"vercel_lire_ressource": route})
        self.assertEqual(resultat, "texte lu")
        faux.assert_awaited_once_with(URL, "__classinus_lire_ressource", {"uri": "doc://a"}, {"Authorization": "Bearer a"})


if __name__ == "__main__":
    unittest.main()
