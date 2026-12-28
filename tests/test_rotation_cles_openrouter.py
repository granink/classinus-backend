"""Rotation entre les cles OpenRouter : quelles cles, quels refus, quand passer a la suivante."""
import types
import unittest

from core import rotation_cles_openrouter as rotation

NS = types.SimpleNamespace
PAR_JOUR = "Rate limit exceeded: free-models-per-day. Add 10 credits"


class Refus(Exception):
    def __init__(self, statut, message=""):
        super().__init__(message)
        self.status_code = statut


def client(reponses, cles=("a", "b")):
    """reponses : {cle: erreur a lever, ou rien pour repondre}. Rend (client, cles appelees)."""
    appels = []

    def fabrique(cle):
        def creer(**arguments):
            appels.append(cle)
            if reponses.get(cle):
                raise reponses[cle]
            return cle

        return NS(chat=NS(completions=NS(create=creer)), base_url="http://faux")

    return rotation.ClientRotatif(cles, fabrique), appels


def appeler(c, modele="x/y:free"):
    return c.chat.completions.create(model=modele)


class Cles(unittest.TestCase):
    def test_ordre_sans_doublon(self):
        environnement = {
            "OPENROUTER_API_KEY_10": "j", "OPENROUTER_API_KEY_2": "b", "OPENROUTER_API_KEY": "z",
            "OPENROUTER_API_KEY_5": "e", "OPENROUTER_API_KEY_3": "", "OPENROUTER_BASE_URL": "u",
        }
        self.assertEqual(rotation.cles_disponibles("e", environnement), ["e", "z", "b", "j"])


class Rotation(unittest.TestCase):
    def setUp(self):
        rotation.reinitialiser()
        self.addCleanup(rotation.reinitialiser)

    def test_limite_du_jour_passe_a_la_suivante_et_ne_reessaie_pas(self):
        c, appels = client({"a": Refus(429, PAR_JOUR)})
        self.assertEqual(appeler(c), "b")
        self.assertEqual(appeler(c), "b")
        self.assertEqual(appels, ["a", "b", "b"])

    def test_limite_gratuite_laisse_les_modeles_payants(self):
        reponses = {"a": Refus(429, PAR_JOUR)}
        c, appels = client(reponses)
        appeler(c)
        del reponses["a"]
        self.assertEqual(appeler(c, "openai/gpt"), "a")

    def test_toutes_refusees_le_dernier_refus_remonte_sans_nouvel_appel(self):
        c, appels = client({"a": Refus(429, PAR_JOUR), "b": Refus(429, PAR_JOUR)})
        for _ in range(3):
            with self.assertRaises(Refus):
                appeler(c)
        self.assertEqual(appels, ["a", "b"])

    def test_credit_epuise_et_cle_invalide(self):
        for statut in (401, 402):
            rotation.reinitialiser()
            c, _ = client({"a": Refus(statut)})
            self.assertEqual(appeler(c, "openai/gpt"), "b")

    def test_modele_sature_ne_change_pas_de_cle(self):
        c, appels = client({"a": Refus(429, "temporarily rate-limited upstream")})
        with self.assertRaises(Refus):
            appeler(c)
        self.assertEqual(appels, ["a"])

    def test_panne_passagere_un_seul_nouvel_essai(self):
        c, appels = client({"a": Refus(502)})
        with self.assertRaises(Refus):
            appeler(c)
        self.assertEqual(appels, ["a", "a"])

    def test_remise_a_zero_a_minuit_utc(self):
        portee, retour = rotation.refus_de_la_cle(Refus(429, PAR_JOUR), "x:free", maintenant=86400 * 10 + 5)
        self.assertEqual((portee, retour), (rotation.GRATUIT, 86400 * 11))


if __name__ == "__main__":
    unittest.main()
