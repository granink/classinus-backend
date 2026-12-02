"""
Prechauffage a l'arrivee de la personne dans l'appli (01/12/2026, ordre de Bourama : la reponse du
chat n'attend jamais ce dont elle n'a pas besoin ; ce qui peut se preparer des l'arrivee doit se
preparer a l'arrivee, pas quand la question part).

Des qu'une personne connectee fait sa premiere requete d'une serie (l'appli en envoie une douzaine a
l'ouverture), on prepare en arriere-plan, tout en meme temps, ce que son prochain message du chat
lira :

- ses serveurs MCP personnalises (une lecture, partagee par la liste d'outils, les categories et les
  etats) puis la decouverte de leurs outils ;
- l'etat de ses connexions (Google, Microsoft, Netlify...).

Aucune de ces taches ne touche a une autorisation (barriere de securite, relue a chaque tour).
Le declenchement ne fait jamais attendre la requete en cours et ne leve jamais d'exception. Une
meme personne n'est prechauffee qu'une fois par DELAI_ENTRE_PRECHAUFFAGES_SECONDES.
"""

import logging
import os
import threading
import time

from taches_fond import lancer_en_fond

try:
    DELAI_ENTRE_PRECHAUFFAGES_SECONDES = float(os.getenv("PRECHAUFFAGE_DELAI_SECONDES", "120"))
except ValueError:
    DELAI_ENTRE_PRECHAUFFAGES_SECONDES = 120.0

_derniers = {}
_verrou = threading.Lock()


def _serveurs_perso(user_id):
    from connexions.mcp_personnalises import prechauffer_serveurs_du_compte, lister_outils_pour_utilisateur

    prechauffer_serveurs_du_compte(user_id)
    # attente_max=0 : lance la decouverte des serveurs sans liste connue, sans rien attendre.
    lister_outils_pour_utilisateur(user_id, attente_max=0)


def _connexions(user_id):
    import etat_connexions

    etat_connexions.etats_connexions(user_id)


def declencher_prechauffage(user_id):
    """Lance le prechauffage de cette personne si elle ne l'a pas eu recemment. Rend la main tout de suite."""
    if not user_id:
        return False
    try:
        maintenant = time.time()
        with _verrou:
            if maintenant - _derniers.get(user_id, 0) < DELAI_ENTRE_PRECHAUFFAGES_SECONDES:
                return False
            _derniers[user_id] = maintenant
            if len(_derniers) > 5000:
                for cle in [c for c, t in _derniers.items() if maintenant - t >= DELAI_ENTRE_PRECHAUFFAGES_SECONDES]:
                    _derniers.pop(cle, None)
        lancer_en_fond(_serveurs_perso, user_id, nom="prechauffage_serveurs_perso")
        lancer_en_fond(_connexions, user_id, nom="prechauffage_connexions")
        return True
    except Exception as e:
        logging.error(f"ERREUR (declenchement du prechauffage) : {type(e).__name__} : {e}")
        return False
