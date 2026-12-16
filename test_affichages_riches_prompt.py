"""Les blocs d'affichage ajoutés le 04/12/2026 (météo, produits, étapes ; recette et itinéraire retirés des consignes le 16/12/2026).

Le modèle ne peut les utiliser que si ses consignes les décrivent, avec les mêmes noms de champs que
ceux que le frontend lit (lib/affichagesRiches.ts, dépôt classinus-frontend). Le client Thonny, qui ne
sait pas les afficher, ne doit jamais les voir.
"""

import json
import re
from unittest.mock import patch

import construction_system_prompt as csp
from profils_agents import INSTRUCTIONS_FORMATS_AFFICHAGE

BLOCS = ("meteo", "produits", "etapes", "skills")

# Retirés des consignes le 16/12/2026 (libérer du prompt système) : le frontend sait toujours les afficher,
# pour ne pas casser les messages déjà générés. Le modèle ne doit plus les écrire.
BLOCS_RETIRES = ("recette", "itineraire")

# Champs obligatoires lus par le frontend pour chaque bloc : s'ils changent là-bas, ce test le dit ici.
CHAMPS_ATTENDUS = {
    "meteo": ('"lieu"', '"actuel"', '"jours"', '"temperature"', '"condition"'),
    "produits": ('"produits"', '"nom"', '"prix"', '"attributs"', '"label"', '"valeur"', '"avantages"', '"inconvenients"'),
    "etapes": ('"etapes"', '"titre"', '"description"'),
    "skills": ('"skills"', '"source"', '"nom"', '"description"', '"id"', '"depot"', '"dossier"', '"etoiles"'),
}


def _ligne_du_bloc(nom):
    for ligne in INSTRUCTIONS_FORMATS_AFFICHAGE.splitlines():
        if ligne.startswith("- ```%s``` :" % nom):
            return ligne
    return ""


def test_chaque_bloc_est_decrit_au_modele():
    for nom in BLOCS:
        ligne = _ligne_du_bloc(nom)
        assert ligne, "bloc %s absent des consignes d'affichage" % nom
        for champ in CHAMPS_ATTENDUS[nom]:
            assert champ in ligne, "%s : champ %s non décrit" % (nom, champ)


def test_les_blocs_sont_dans_la_section_formats_enrichis():
    section = INSTRUCTIONS_FORMATS_AFFICHAGE.split("<formats_enrichis>")[1].split("</formats_enrichis>")[0]
    for nom in BLOCS:
        assert "- ```%s``` :" % nom in section


def test_les_consignes_ajoutees_n_ont_pas_de_double_tiret():
    for nom in BLOCS:
        assert "--" not in _ligne_du_bloc(nom)


def test_les_chiffres_et_adresses_ne_viennent_jamais_de_la_memoire_du_modele():
    assert "jamais de ta mémoire" in _ligne_du_bloc("meteo")
    assert "jamais de ta mémoire" in _ligne_du_bloc("produits")


def test_un_comparatif_demande_deux_produits_au_moins():
    assert "au moins deux produits" in _ligne_du_bloc("produits")


def test_recette_et_itineraire_ne_sont_plus_dans_les_consignes():
    for nom in BLOCS_RETIRES:
        assert not _ligne_du_bloc(nom)
        assert "```%s```" % nom not in INSTRUCTIONS_FORMATS_AFFICHAGE


def test_les_exemples_json_des_consignes_restent_lisibles():
    # Chaque description cite des champs entre guillemets droits : au moins un objet {...} par bloc.
    for nom in BLOCS:
        assert re.search(r"JSON \{.*\}", _ligne_du_bloc(nom)), nom


def _prompt(**kwargs):
    with patch.object(csp, "get_system_prompt", return_value="IDENTITE_AGENT"):
        return csp._construire_system_prompt("bonjour", "agent-test", user_id="u1", **kwargs)


def test_le_site_recoit_les_nouveaux_blocs():
    prompt = _prompt(client=None)
    for nom in BLOCS:
        assert "```%s```" % nom in prompt


def test_le_client_thonny_ne_recoit_pas_les_nouveaux_blocs():
    prompt = _prompt(client="thonny")
    for nom in BLOCS:
        assert "```%s```" % nom not in prompt
    assert json.dumps("meteo") not in prompt


def test_le_bloc_skills_n_est_jamais_ecrit_de_sa_propre_initiative():
    ligne = _ligne_du_bloc("skills")
    assert "JAMAIS ce bloc de ta propre initiative" in ligne
    assert "ajoute lui-même" in ligne
    assert "jamais inventés" in ligne
