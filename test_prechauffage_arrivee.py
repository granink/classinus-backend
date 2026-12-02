"""
Prechauffage a l'arrivee dans l'appli (01/12/2026, ordre de Bourama : la reponse du chat n'attend
jamais ce dont elle n'a pas besoin).

La premiere requete connectee d'une serie prepare, en arriere-plan, ce que le prochain message du
chat lira. Elle ne retarde jamais la requete en cours, et une meme personne n'est prechauffee qu'une
fois par delai.
"""

import os
import sys
import threading
import time
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("SUPABASE_URL", "https://x.supabase.co")
os.environ.setdefault("SUPABASE_SECRET", "dummy")

RACINE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "core"))

import prechauffage_arrivee as pre


def _attendre(condition, delai=3.0):
    fin = time.time() + delai
    while time.time() < fin:
        if condition():
            return True
        time.sleep(0.01)
    return False


def setup_function(_):
    with pre._verrou:
        pre._derniers.clear()


def test_le_declenchement_rend_la_main_et_lance_les_deux_taches():
    vus = []

    def _lent(user_id):
        time.sleep(0.5)
        vus.append(user_id)

    with patch.object(pre, "_serveurs_perso", _lent), patch.object(pre, "_connexions", _lent):
        debut = time.time()
        assert pre.declencher_prechauffage("u1") is True
        assert time.time() - debut < 0.2
        assert _attendre(lambda: len(vus) == 2)
    assert vus == ["u1", "u1"]


def test_une_personne_n_est_prechauffee_qu_une_fois_par_delai():
    with patch.object(pre, "_serveurs_perso", lambda u: None), patch.object(pre, "_connexions", lambda u: None):
        assert pre.declencher_prechauffage("u2") is True
        assert pre.declencher_prechauffage("u2") is False
        assert pre.declencher_prechauffage("u3") is True


def test_apres_le_delai_la_personne_est_reprechauffee():
    with patch.object(pre, "_serveurs_perso", lambda u: None), patch.object(pre, "_connexions", lambda u: None):
        assert pre.declencher_prechauffage("u4") is True
        pre._derniers["u4"] = time.time() - pre.DELAI_ENTRE_PRECHAUFFAGES_SECONDES - 1
        assert pre.declencher_prechauffage("u4") is True


def test_sans_personne_rien_n_est_lance():
    assert pre.declencher_prechauffage(None) is False
    assert pre.declencher_prechauffage("") is False


def test_une_erreur_dans_une_tache_ne_remonte_pas():
    def _casse(user_id):
        raise RuntimeError("panne")

    with patch.object(pre, "_serveurs_perso", _casse), patch.object(pre, "_connexions", _casse):
        assert pre.declencher_prechauffage("u5") is True
        time.sleep(0.2)


def test_les_taches_ne_touchent_pas_aux_autorisations():
    import inspect
    source = inspect.getsource(pre)
    assert "charger_autorisations" not in source
    assert "AutorisationsDuTour" not in source


def test_l_authentification_declenche_hors_chat_et_jamais_pour_le_chat():
    from api import auth

    appels = []
    utilisateur = SimpleNamespace(id="u6")
    with patch.object(pre, "declencher_prechauffage", lambda uid: appels.append(uid)):
        auth._prechauffer_si_arrivee(SimpleNamespace(url=SimpleNamespace(path="/api/skills")), utilisateur)
        auth._prechauffer_si_arrivee(SimpleNamespace(url=SimpleNamespace(path="/api/chat")), utilisateur)
        auth._prechauffer_si_arrivee(SimpleNamespace(url=SimpleNamespace(path="/api/chat/reprise")), utilisateur)
    assert appels == ["u6"]


def test_l_authentification_ne_leve_jamais():
    from api import auth

    def _casse(uid):
        raise RuntimeError("panne")

    with patch.object(pre, "declencher_prechauffage", _casse):
        auth._prechauffer_si_arrivee(SimpleNamespace(url=SimpleNamespace(path="/api/skills")), SimpleNamespace(id="u7"))
    auth._prechauffer_si_arrivee(SimpleNamespace(), None)
