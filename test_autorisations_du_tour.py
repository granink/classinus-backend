"""
Autorisations permanentes : le modele n'attend plus leur lecture (01/12/2026, ordre de Bourama :
la reponse du chat n'attend jamais ce dont elle n'a pas besoin).

Avant : deux requetes Supabase l'une apres l'autre avant l'appel au modele. Maintenant : elles
partent en meme temps, en arriere-plan, et ne sont attendues que si le modele demande un outil.
Ce n'est pas un cache : la lecture est refaite a chaque tour (une autorisation retiree ne sert plus).
"""

import os
import sys
import time
from unittest.mock import MagicMock, patch

os.environ.setdefault("SUPABASE_URL", "https://x.supabase.co")
os.environ.setdefault("SUPABASE_SECRET", "dummy")

RACINE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "core"))

import autorisations_outils as ao


def _faux_table(cles, delai):
    faux = MagicMock()

    def _execute():
        time.sleep(delai)
        resultat = MagicMock()
        resultat.data = [{"cle": c} for c in cles]
        return resultat

    faux.table.return_value.select.return_value.eq.return_value.execute.side_effect = _execute
    return faux


def _serveurs_lents(delai, valeur):
    def _lire(user_id):
        time.sleep(delai)
        return frozenset(valeur)
    return _lire


def test_les_deux_lectures_partent_en_meme_temps():
    with patch.object(ao, "_supabase_memoire", _faux_table(["notion_x"], 0.5)), \
         patch.object(ao, "_serveurs_autorises_en_bloc", _serveurs_lents(0.5, ["serveur:1"])):
        debut = time.time()
        cles = ao.charger_autorisations("u1")
        duree = time.time() - debut
    assert cles == frozenset({"notion_x", "serveur:1"})
    assert duree < 0.9, f"les lectures se suivent encore ({duree:.2f} s)"


def test_autorisations_du_tour_rend_la_main_tout_de_suite():
    with patch.object(ao, "_supabase_memoire", _faux_table(["notion_x"], 0.5)), \
         patch.object(ao, "_serveurs_autorises_en_bloc", _serveurs_lents(0.5, [])):
        debut = time.time()
        autorisations = ao.AutorisationsDuTour("u1")
        assert time.time() - debut < 0.2
        assert "notion_x" in autorisations
        assert "autre" not in autorisations
        assert bool(autorisations) is True


def test_panne_de_la_table_donne_un_ensemble_vide():
    faux = MagicMock()
    faux.table.side_effect = RuntimeError("base en panne")
    with patch.object(ao, "_supabase_memoire", faux), \
         patch.object(ao, "_serveurs_autorises_en_bloc", _serveurs_lents(0, ["serveur:1"])):
        autorisations = ao.AutorisationsDuTour("u1")
        assert not autorisations
        assert "serveur:1" not in autorisations


def test_panne_des_serveurs_garde_les_cles_de_la_table():
    def _casse(user_id):
        raise RuntimeError("panne")

    with patch.object(ao, "_supabase_memoire", _faux_table(["notion_x"], 0)), \
         patch.object(ao, "_serveurs_autorises_en_bloc", _casse):
        assert ao.charger_autorisations("u1") == frozenset({"notion_x"})


def test_sans_personne_rien_n_est_lu():
    faux = MagicMock()
    with patch.object(ao, "_supabase_memoire", faux):
        autorisations = ao.AutorisationsDuTour(None)
        assert not autorisations
        assert "x" not in autorisations
        assert ao.charger_autorisations(None) == frozenset()
    faux.table.assert_not_called()


def test_une_autorisation_retiree_ne_sert_plus_au_tour_suivant():
    with patch.object(ao, "_serveurs_autorises_en_bloc", _serveurs_lents(0, [])):
        with patch.object(ao, "_supabase_memoire", _faux_table(["notion_x"], 0)):
            assert "notion_x" in ao.AutorisationsDuTour("u1")
        with patch.object(ao, "_supabase_memoire", _faux_table([], 0)):
            assert "notion_x" not in ao.AutorisationsDuTour("u1")
