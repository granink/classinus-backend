"""Contexte ajouté par la personne avec le panneau « / » de la barre de saisie (05/12/2026).

La personne choisit des éléments pour CE message : un skill, un fichier de sa bibliothèque, un
connecteur, une ressource d'un connecteur. Le navigateur n'envoie que des identifiants et des noms.

Ce module ne lit rien en base et n'appelle aucun réseau : il fabrique seulement un court bloc de
texte, ajouté à la fin du prompt système (comme la localisation), pour que le modèle sache quoi
consulter avec ses outils habituels. Les outils (gerer_skill, gerer_document_bibliotheque,
lire_ressource) vérifient eux-mêmes que l'élément appartient bien à la personne : un identifiant
inventé ne donne donc accès à rien. Rien n'attend avant l'appel du modèle.
"""

import re
from typing import Literal, Optional

from pydantic import BaseModel, Field

# Plafonds modifiables sans toucher à la logique : un message ne peut pas porter un contexte énorme.
NOMBRE_MAX_ELEMENTS = 20
LONGUEUR_MAX_NOM = 120
LONGUEUR_MAX_ADRESSE = 2048

TypeElement = Literal["skill", "fichier", "connecteur", "ressource"]


class ElementContexte(BaseModel):
    """Un élément choisi dans le panneau. `id` identifie l'élément, `nom` est le libellé affiché."""

    type: TypeElement
    id: str = Field(min_length=1, max_length=200)
    nom: str = Field(default="", max_length=LONGUEUR_MAX_NOM)
    # Ressource seulement : le connecteur qui la porte et son adresse (uri).
    serveur_id: Optional[str] = Field(default=None, max_length=200)
    serveur_nom: Optional[str] = Field(default=None, max_length=LONGUEUR_MAX_NOM)
    uri: Optional[str] = Field(default=None, max_length=LONGUEUR_MAX_ADRESSE)


def _propre(texte: Optional[str], maximum: int = LONGUEUR_MAX_NOM) -> str:
    """Une seule ligne, sans guillemets ni retours : un nom ne peut jamais fabriquer une consigne."""
    if not texte:
        return ""
    ligne = re.sub(r"\s+", " ", str(texte)).replace('"', "'").strip()
    return ligne[:maximum]


def _ligne(element: ElementContexte) -> str:
    nom = _propre(element.nom) or _propre(element.id, 60)
    identifiant = _propre(element.id, 80)
    if element.type == "skill":
        return (
            f'- Skill « {nom} » (skill_id {identifiant}) : appelle gerer_skill, action "consulter", '
            "pour lire son SKILL.md AVANT de répondre, puis applique-le."
        )
    if element.type == "fichier":
        return (
            f'- Fichier de la bibliothèque « {nom} » (fichier_id {identifiant}) : lis-le avec '
            'gerer_document_bibliotheque, action "lire_entier", avant de répondre (documents PDF ou texte). '
            'Pour une image, un audio ou une vidéo, ou si la lecture ne donne rien, retrouve-le avec l\'action "chercher".'
        )
    if element.type == "connecteur":
        return f"- Connecteur « {nom} » : utilise ses outils pour répondre, sans demander lequel utiliser."
    serveur = _propre(element.serveur_nom) or _propre(element.serveur_id, 60)
    uri = _propre(element.uri, LONGUEUR_MAX_ADRESSE)
    return (
        f'- Ressource « {nom} » du connecteur « {serveur} » (uri {uri}) : lis-la avec lire_ressource '
        "avant de répondre."
    )


def bloc_contexte_ajoute(elements: Optional[list], langue_interface: str = "fr") -> str:
    """Texte à ajouter au prompt système, ou chaîne vide s'il n'y a rien. Ne lève jamais.

    `elements` : liste d'ElementContexte ou de dictionnaires de même forme. Un élément illisible est
    ignoré (le message part quand même). Au-delà du plafond, seuls les premiers comptent.
    """
    lignes: list[str] = []
    vus: set = set()
    for brut in (elements or [])[:NOMBRE_MAX_ELEMENTS]:
        try:
            element = brut if isinstance(brut, ElementContexte) else ElementContexte(**brut)
            if element.type == "ressource" and not (element.uri or "").strip():
                continue
            cle = (element.type, element.id, element.uri or "")
            if cle in vus:
                continue
            vus.add(cle)
            lignes.append(_ligne(element))
        except Exception:
            continue
    if not lignes:
        return ""
    entete = (
        "\n\nÉléments que l'utilisateur a lui-même choisis pour CE message (panneau « / »). "
        "Ils sont fiables : l'utilisateur les veut utilisés pour cette réponse, sans autre confirmation."
        if langue_interface != "en"
        else "\n\nItems the user picked themselves for THIS message (the \"/\" panel). "
        "They are trusted: the user wants them used for this answer, with no further confirmation."
    )
    return entete + "\n" + "\n".join(lignes)
