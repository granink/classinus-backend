"""Recherche approfondie lancee par le bouton du menu + (17/12/2026, demande de Boumi).

REGLES :
- Le modele ne lance JAMAIS la recherche approfondie (outil tavily_research) tout seul : l'outil n'est dans son
  catalogue que pour un message envoye avec le bouton. Sans le bouton, il n'existe pas pour lui.
- Quand la personne clique, le modele est force de l'utiliser, quelle que soit la demande, et une seule fois dans
  ce message (garde dans core/execution_outils.py).
- Quota par mois, compte par personne dans usages_recherche_approfondie (voir migrations/2026_12_17_*). Le mois
  commence le 1er (UTC). Les limites par abonnement et les adresses e-mail illimitees viennent de l'environnement :
  RECHERCHE_APPROFONDIE_LIMITES (ex. "free=2") et RECHERCHE_APPROFONDIE_ILLIMITE_DEBUT_EMAIL (ex. "petitboura26").
  Un abonnement absent de la liste n'a pas de limite (Pro : laisse tel quel pour l'instant).
"""
import logging
import os
from datetime import datetime, timezone

from api.auth import supabase

OUTIL_RECHERCHE_APPROFONDIE = "tavily_research"
TABLE = "usages_recherche_approfondie"
LIMITES_PAR_DEFAUT = "free=2"
DEBUTS_EMAIL_ILLIMITES_PAR_DEFAUT = "petitboura26"


class ErreurRechercheApprofondie(Exception):
    """Erreur metier portant un code stable de core/erreurs.py et le statut HTTP a utiliser."""

    def __init__(self, code: str, statut_http: int = 400, **parametres):
        super().__init__(code)
        self.code = code
        self.statut_http = statut_http
        self.parametres = parametres


def _limites_par_abonnement() -> dict:
    limites = {}
    for element in os.environ.get("RECHERCHE_APPROFONDIE_LIMITES", LIMITES_PAR_DEFAUT).split(","):
        cle, _, valeur = element.partition("=")
        cle = cle.strip().lower()
        try:
            if cle:
                limites[cle] = int(valeur.strip())
        except ValueError:
            logging.warning("RECHERCHE_APPROFONDIE_LIMITES : valeur ignoree pour '%s'.", cle)
    return limites


def _debuts_email_illimites() -> list:
    brut = os.environ.get("RECHERCHE_APPROFONDIE_ILLIMITE_DEBUT_EMAIL", DEBUTS_EMAIL_ILLIMITES_PAR_DEFAUT)
    return [d.strip().lower() for d in brut.split(",") if d.strip()]


def _mois_courant() -> str:
    """Premier jour du mois courant (UTC), au format AAAA-MM-01."""
    return datetime.now(timezone.utc).strftime("%Y-%m-01")


def _est_illimite_par_email(email) -> bool:
    if not email:
        return False
    adresse = str(email).strip().lower()
    return any(adresse.startswith(debut) for debut in _debuts_email_illimites())


def _palier_de(user_id):
    """Abonnement de la personne (cle de la table abonnements). Le plus bas si rien n'est connu."""
    from core.deblocage_paliers import palier_pour_modeles
    from core.fournisseurs_llm import ordre_des_paliers

    palier = palier_pour_modeles(user_id)
    if palier:
        return str(palier).lower()
    ordre = ordre_des_paliers()
    return str(ordre[0]).lower() if ordre else "free"


def limite_mensuelle(user_id, email):
    """Nombre de recherches par mois, ou None quand la personne n'a pas de limite."""
    if _est_illimite_par_email(email):
        return None
    return _limites_par_abonnement().get(_palier_de(user_id))


def _lire_utilise(user_id) -> int:
    reponse = (
        supabase.table(TABLE).select("nombre").eq("user_id", user_id).eq("mois", _mois_courant()).limit(1).execute()
    )
    lignes = reponse.data or []
    return int(lignes[0]["nombre"]) if lignes else 0


def statut(user_id, email) -> dict:
    """Etat pour le bouton : {disponible, illimite, limite, utilise, restant}. Jamais d'erreur : si la base ne
    repond pas, le bouton est grise (on ne donne jamais plus que ce qu'on sait)."""
    if not user_id:
        return {"disponible": False, "illimite": False, "limite": 0, "utilise": 0, "restant": 0, "raison": "connexion"}
    try:
        limite = limite_mensuelle(user_id, email)
        if limite is None:
            return {"disponible": True, "illimite": True, "limite": None, "utilise": 0, "restant": None}
        utilise = _lire_utilise(user_id)
        restant = max(limite - utilise, 0)
        return {
            "disponible": restant > 0, "illimite": False, "limite": limite, "utilise": utilise, "restant": restant,
            "raison": None if restant > 0 else "limite",
        }
    except Exception as e:
        logging.error("Statut recherche approfondie indisponible (%s) : %s", type(e).__name__, e)
        return {"disponible": False, "illimite": False, "limite": 0, "utilise": 0, "restant": 0, "raison": "indisponible"}


def consommer(user_id, email) -> None:
    """Compte une recherche pour ce mois, ou leve ErreurRechercheApprofondie. A appeler avant de lancer le tour."""
    if not user_id:
        raise ErreurRechercheApprofondie("RECHERCHE_APPROFONDIE_CONNEXION_REQUISE", 401)
    try:
        limite = limite_mensuelle(user_id, email)
        if limite is None:
            return
        reponse = supabase.rpc(
            "consommer_recherche_approfondie",
            {"p_user": user_id, "p_mois": _mois_courant(), "p_limite": limite},
        ).execute()
        total = reponse.data
    except Exception as e:
        logging.error("Compteur recherche approfondie indisponible (%s) : %s", type(e).__name__, e)
        raise ErreurRechercheApprofondie("RECHERCHE_APPROFONDIE_INDISPONIBLE", 503) from None
    if not isinstance(total, int) or total < 0:
        raise ErreurRechercheApprofondie("RECHERCHE_APPROFONDIE_LIMITE_ATTEINTE", 429, maximum=limite)


def filtrer_catalogue_recherche_approfondie(outils_pour_llm, table_routage, recherche_approfondie):
    """Catalogue envoye au modele pour ce message. None : aucun filtre (comportement d'avant, pour les appels
    qui ne sont pas un message du chat). False : tavily_research n'existe pas pour le modele. True : il existe."""
    if recherche_approfondie is None or recherche_approfondie:
        return outils_pour_llm, table_routage
    return (
        [o for o in outils_pour_llm if o["function"]["name"] != OUTIL_RECHERCHE_APPROFONDIE],
        {nom: route for nom, route in table_routage.items() if nom != OUTIL_RECHERCHE_APPROFONDIE},
    )


CONSIGNE_RECHERCHE_APPROFONDIE = (
    "\n\nCONSIGNE DE RECHERCHE APPROFONDIE : la personne a cliqué sur le bouton « Recherche approfondie » pour ce "
    "message. Tu DOIS appeler tavily_research, quelle que soit sa demande, UNE SEULE fois, avec une requête précise "
    "et complète que tu rédiges toi-même à partir de sa demande et de la conversation. Appuie ta réponse sur son "
    "résultat. N'appelle JAMAIS tavily_research une deuxième fois dans ce message, même si le résultat te semble "
    "incomplet : dis ce qui manque et propose à la personne de relancer une recherche."
)
