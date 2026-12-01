"""
Autorisations permanentes des actions sensibles (bouton "Toujours autoriser",
demande de Bourama, 31/10/2026).

Quand la personne clique sur "Toujours autoriser" au lieu de "Confirmer", la
clé de l'action (le nom de l'outil, ou "outil:action" pour les outils à
plusieurs actions) est gardée en base pour CETTE personne. Les fois suivantes,
cette action précise ne redemande plus rien. Rien d'autre n'est autorisé :
une autre action du même service redemande toujours confirmation.

Table : autorisations_outils_permanentes (user_id, cle, nom_lisible, created_at).
La personne les retire depuis Applications connectées (api/autorisations_outils.py).
"""

import collections.abc
import concurrent.futures
import logging
import threading

from core.outils_generation_commun import _supabase_memoire
from taches_fond import lancer_avec_resultat
from registre_outils import (
    AUTORISATION_PERMANENTE_INTERDITE,
    OUTILS_SENSIBLES,
    est_outil_sensible_serveur_personnel,
)

TABLE = "autorisations_outils_permanentes"
LONGUEUR_MAX_CLE = 200
LONGUEUR_MAX_NOM = 300


# Application de l'écran Applications connectées (noms de lib/outils.ts côté frontend)
# à laquelle appartient une action, d'après le début de son nom.
_APPLI_PAR_PREFIXE = (
    ("gerer_depot_github", "github"),
    ("notion-", "notion"),
    ("higgsfield_", "higgsfield_mcp"),
    ("vercel_", "vercel_mcp"),
    ("railway_", "railway_mcp"),
    ("supabase_", "supabase_mcp"),
    ("render_", "render_mcp"),
    ("cloudflare_", "cloudflare_mcp"),
    ("netlify_", "netlify_mcp"),
    ("gmail_", "google_gmail_mcp"),
    ("gdocs_", "google_docs_mcp"),
    ("gsheets_", "google_sheets_mcp"),
    ("gslides_", "google_slides_mcp"),
    ("gcal_", "google_calendar_mcp"),
    ("gchat_", "google_chat_mcp"),
    ("gclass_", "google_classroom_mcp"),
    ("gpeople_", "google_people_mcp"),
    ("ms365_", "microsoft_mcp"),
    ("custommcp_", "mcp_personnalise"),
)


def appli_de_cle(cle):
    """Nom de l'application concernée, ou None si elle n'est dans aucune."""
    for prefixe, appli in _APPLI_PAR_PREFIXE:
        if cle.startswith(prefixe):
            return appli
    return None


def cle_valide(cle):
    """True seulement pour une action qui demande normalement une confirmation."""
    if not isinstance(cle, str) or not cle or len(cle) > LONGUEUR_MAX_CLE:
        return False
    if cle in AUTORISATION_PERMANENTE_INTERDITE:
        return False
    return cle in OUTILS_SENSIBLES or est_outil_sensible_serveur_personnel(cle)


def _lire_cles_table(user_id):
    """Clés lues dans la table des autorisations, ou None si la lecture échoue."""
    try:
        lignes = (
            _supabase_memoire.table(TABLE).select("cle").eq("user_id", user_id).execute()
        ).data or []
        # Une autorisation déjà en base pour une action qui exige toujours la confirmation est
        # ignorée : la personne sera de nouveau interrogée à chaque fois.
        return frozenset(
            ligne["cle"] for ligne in lignes if ligne["cle"] not in AUTORISATION_PERMANENTE_INTERDITE
        )
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (lecture {TABLE} user={user_id}) : {e}")
        return None


def charger_autorisations(user_id):
    """
    Ensemble des clés autorisées pour cette personne. Vide en cas de panne (donc on redemande).

    Les deux lectures (table des autorisations, serveurs autorisés en bloc) partent en même
    temps (01/12/2026) au lieu de se suivre : le temps total est celui de la plus lente.
    """
    if not user_id:
        return frozenset()
    futur_serveurs = _lire_serveurs_dans_un_fil(user_id)
    cles = _lire_cles_table(user_id)
    if cles is None:
        return frozenset()
    try:
        serveurs = futur_serveurs.result(timeout=DELAI_MAX_LECTURE_AUTORISATIONS_SECONDES)
    except Exception as e:
        logging.warning(f"Autorisations en bloc des MCP personnels indisponibles : {type(e).__name__}")
        serveurs = None
    return cles | (serveurs or frozenset())


DELAI_MAX_LECTURE_AUTORISATIONS_SECONDES = 30


def _lire_serveurs_dans_un_fil(user_id):
    """
    Lance la lecture des serveurs autorisés en bloc dans un fil à elle, et rend un Future.
    Fil dédié et non le groupe de tâches de fond : cette lecture est elle-même attendue par une
    tâche de ce groupe, et une attente imbriquée dans le même groupe peut le bloquer sous charge.
    """
    futur = concurrent.futures.Future()

    def _travail():
        try:
            futur.set_result(_serveurs_autorises_en_bloc(user_id))
        except Exception as e:
            futur.set_exception(e)

    threading.Thread(target=_travail, daemon=True, name="autorisations-serveurs").start()
    return futur


class AutorisationsDuTour(collections.abc.Set):
    """
    Autorisations permanentes de la personne, lues en arrière-plan dès le début du tour et
    attendues seulement au moment où une décision de confirmation en a besoin (01/12/2026,
    ordre de Bourama : la réponse du chat n'attend jamais ce dont elle n'a pas besoin).

    Ce n'est PAS un cache : la lecture est refaite à chaque tour, donc une autorisation retirée
    ne sert plus au tour suivant. Elle n'est simplement plus sur la voie qui mène au modèle, car
    seule une demande d'outil la consulte. Se comporte comme un frozenset (`in`, `bool`). En cas
    de panne ou de lecture trop longue, l'ensemble est vide : la confirmation est redemandée.
    """

    def __init__(self, user_id):
        self._futur = lancer_avec_resultat(charger_autorisations, user_id, nom="autorisations_du_tour") if user_id else None

    def _cles(self):
        if self._futur is None:
            return frozenset()
        try:
            return self._futur.result(timeout=DELAI_MAX_LECTURE_AUTORISATIONS_SECONDES + 5) or frozenset()
        except Exception as e:
            logging.error(f"ERREUR (attente des autorisations du tour) : {type(e).__name__}")
            return frozenset()

    def __contains__(self, cle):
        return cle in self._cles()

    def __iter__(self):
        return iter(self._cles())

    def __len__(self):
        return len(self._cles())


def _serveurs_autorises_en_bloc(user_id):
    """Repères des serveurs perso dont les outils non sensibles sont autorisés d'un coup (17/11/2026).

    Ne lève jamais d'exception : en cas de problème, la confirmation est demandée comme avant."""
    try:
        from connexions.mcp_personnalises import autorisations_serveurs_pour_utilisateur
        return autorisations_serveurs_pour_utilisateur(user_id)
    except Exception as e:
        logging.warning(f"Autorisations en bloc des MCP personnels indisponibles : {type(e).__name__}")
        return frozenset()


def lister_autorisations(user_id):
    """Lignes complètes pour l'écran Applications connectées. Lève l'erreur de la base."""
    lignes = (
        _supabase_memoire.table(TABLE)
        .select("cle, nom_lisible, created_at")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    ).data or []
    return [{**ligne, "nom_lisible": _nom_lisible_a_afficher(ligne), "appli": appli_de_cle(ligne["cle"])} for ligne in lignes]


def _nom_lisible_a_afficher(ligne):
    """Texte montré dans la liste. Un outil de serveur personnalisé garde son vrai nom : les lignes anciennes disaient toutes « Action sur <serveur> »."""
    cle = ligne["cle"]
    if cle.startswith("custommcp_"):
        try:
            from connexions.mcp_personnalises import libelle_depuis_cle_outil
            return libelle_depuis_cle_outil(cle) or ligne.get("nom_lisible")
        except Exception:
            pass
    return ligne.get("nom_lisible")


def enregistrer_autorisation(user_id, cle, nom_lisible):
    """Garde l'autorisation. False si la clé n'est pas une action sensible ou si la base échoue."""
    if not user_id or not cle_valide(cle):
        return False
    try:
        _supabase_memoire.table(TABLE).upsert(
            {"user_id": user_id, "cle": cle, "nom_lisible": (nom_lisible or cle)[:LONGUEUR_MAX_NOM]},
            on_conflict="user_id,cle",
        ).execute()
        return True
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (écriture {TABLE} user={user_id} cle={cle}) : {e}")
        return False


def retirer_autorisation(user_id, cle):
    """Retire l'autorisation. Lève l'erreur de la base."""
    _supabase_memoire.table(TABLE).delete().eq("user_id", user_id).eq("cle", cle).execute()
