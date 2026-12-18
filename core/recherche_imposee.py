"""Recherche imposée (07/12/2026 pour la recherche web, 18/12/2026 pour la recherche approfondie).

Boutons « Forcer une recherche web » et « Recherche approfondie » : le serveur lance lui-même la
recherche avant le premier appel au modèle, aucun modèle ne peut l'ignorer, quel que soit le
fournisseur. Les résultats sont joints en texte au message de la personne, et non comme un faux
appel d'outil, que plusieurs fournisseurs refusent (raisonnement ou signature manquants). La ligne
d'outil et les sources s'affichent comme pour une recherche demandée par le modèle.

La recherche approfondie suit exactement le même chemin que la recherche web (18/12/2026, demande de
Bourama : regarder comment fonctionne ce qui marche déjà). Avant, le modèle devait lancer lui-même
tavily_research et il ne le faisait pas.
"""
import json
import logging
import uuid
from dataclasses import dataclass

from execution_outils import _traiter_appels

OUTIL_RECHERCHE = "tavily_search"
OUTIL_RECHERCHE_APPROFONDIE = "tavily_research"
# Longueur maximale d'une requête acceptée par Tavily pour une recherche web.
LONGUEUR_MAX_REQUETE = 400
# La recherche approfondie accepte une description de tâche beaucoup plus longue.
LONGUEUR_MAX_REQUETE_APPROFONDIE = 2000
# En dessous, le message est sans doute une suite (« et son prix ? ») : on ajoute la question d'avant.
SEUIL_MESSAGE_COURT = 60
DEBUT_RESULTATS = "[Résultats de la recherche web demandée par l'utilisateur]"
DEBUT_RESULTATS_APPROFONDIE = "[Résultats de la recherche approfondie demandée par l'utilisateur]"
# Nom du paramètre de la requête pour chaque outil de recherche.
CLE_REQUETE = {OUTIL_RECHERCHE: "query", OUTIL_RECHERCHE_APPROFONDIE: "input"}
# Sections que le frontend écrit à la fin du message enregistré (lib/contexteAjoute.ts) : elles ne font pas
# partie de la question à chercher.
MARQUEURS_FIN_QUESTION = (
    "\n\n[Contexte ajouté par l'utilisateur]\n",
    "\n\n[Recherche approfondie demandée]\n",
    "\n\n[Modèle choisi pour cette question]\n",
)


@dataclass(frozen=True)
class RechercheApprofondieImposee:
    """Requête d'une recherche approfondie à lancer avant la réponse du modèle (bouton du menu +)."""

    requete: str


def _sans_sections_ajoutees(texte):
    fins = [texte.find(m) for m in MARQUEURS_FIN_QUESTION if m in texte]
    return texte[: min(fins)] if fins else texte


def requete_de_recherche(message, historique=None, longueur_max=LONGUEUR_MAX_REQUETE):
    """Texte envoyé au moteur de recherche. Chaîne vide si le message ne contient aucun texte."""
    texte = " ".join(_sans_sections_ajoutees(message or "").split())
    if not texte:
        return ""
    if len(texte) < SEUIL_MESSAGE_COURT:
        for ancien in reversed(historique or []):
            contenu = ancien.get("content")
            if ancien.get("role") == "user" and isinstance(contenu, str):
                precedent = " ".join(_sans_sections_ajoutees(contenu).split())
                if precedent and precedent != texte:
                    place = longueur_max - len(texte) - 1
                    texte = f"{precedent[:place]} {texte}"
                break
    return texte[:longueur_max]


def requete_de_recherche_approfondie(message, historique=None):
    """Requête de la recherche approfondie, ou None quand le message ne contient aucun texte."""
    texte = requete_de_recherche(message, historique, LONGUEUR_MAX_REQUETE_APPROFONDIE)
    return RechercheApprofondieImposee(texte) if texte else None


def lancer_recherche_imposee(requete, messages_agent, table_routage, compteur_sources=None, arret=None, autorisations=None):
    """
    Exécute la recherche, relaie ses événements et joint le résultat au dernier message de la
    personne. `requete` est un texte (recherche web) ou une RechercheApprofondieImposee. messages_agent
    est modifié sans toucher aux messages d'origine (partagés avec la liste de base). Ne fait rien si
    les résultats sont déjà joints (modèle de secours).
    """
    approfondie = isinstance(requete, RechercheApprofondieImposee)
    outil = OUTIL_RECHERCHE_APPROFONDIE if approfondie else OUTIL_RECHERCHE
    debut_resultats = DEBUT_RESULTATS_APPROFONDIE if approfondie else DEBUT_RESULTATS
    texte_requete = requete.requete if approfondie else requete
    position = next((i for i in range(len(messages_agent) - 1, -1, -1) if messages_agent[i].get("role") == "user"), None)
    if position is None or debut_resultats in str(messages_agent[position].get("content")):
        return
    if outil not in table_routage:
        logging.warning("Recherche imposée impossible : %s absent du catalogue.", outil)
        return
    appel = {
        "id": f"recherche_{uuid.uuid4().hex[:24]}",
        "name": outil,
        "arguments": json.dumps({CLE_REQUETE[outil]: texte_requete}, ensure_ascii=False),
    }
    resultats = []
    # La personne vient de demander cette recherche : seul un blocage explicite de sa part l'arrête.
    bloquee = autorisations is not None and autorisations.a_des_blocages()
    yield from _traiter_appels(
        [appel], resultats, table_routage, compteur_sources, arret=arret,
        autorisations=autorisations if bloquee else None,
    )
    contenu = next((m["content"] for m in resultats if m.get("role") == "tool"), None)
    if contenu is None:
        return
    messages_agent[position] = {
        **messages_agent[position],
        "content": f"{messages_agent[position]['content']}\n\n{debut_resultats}\n{contenu}",
    }
