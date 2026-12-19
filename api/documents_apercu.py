"""
Routes de modification d'un document Word depuis l'aperçu (18/12/2026, demande de Bourama, chantier
generation-documents, étape 2). La logique est dans core/reecriture_passage.py.

- POST /api/documents/reecrire-passage : le modèle CHOISI PAR LA PERSONNE propose une réécriture (action
  prédéfinie, ou action "libre" avec la consigne que la personne a écrite). Rien n'est enregistré.
- POST /api/documents/remplacer-passage : remplace le passage dans le document et enregistre une nouvelle
  copie. L'ancien fichier reste intact.

- POST /api/documents/reecrire-cellules et /api/documents/remplacer-cellules : les mêmes deux gestes pour les
  cellules d'un classeur Excel (19/12/2026, logique dans core/reecriture_cellules.py).

Réservé aux comptes connectés (utilisateur_courant : 401 typé sinon, jamais une erreur 500).
"""

import asyncio

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from api.auth import utilisateur_courant
from core.erreurs import erreur_api
from core.limitation_debit import limiteur
from core.reecriture_cellules import creer_version_classeur_modifiee, proposer_reecriture_cellules
from core.reecriture_passage import ReecritureErreur, creer_version_modifiee, proposer_reecriture

router = APIRouter(prefix="/api/documents", tags=["documents"])

_LIMITE_REECRITURE = "30/minute"
_LIMITE_REMPLACEMENT = "20/minute"


def _langue(request: Request) -> str:
    valeur = request.headers.get("accept-language", "fr").split(",", 1)[0].strip().lower()
    return "en" if valeur.startswith("en") else "fr"


class ReecrirePassagePayload(BaseModel):
    texte: str
    action: str
    # Modèle et effort choisis par la personne avec les boutons du chat (mêmes valeurs que pour un message).
    modele: str | None = None
    effort: str | None = None
    # Seulement pour action "libre" : ce que la personne a écrit pour dire ce qu'elle veut changer.
    consigne: str | None = None


class ReecrirePassageReponse(BaseModel):
    texte: str


class RemplacerPassagePayload(BaseModel):
    url: str
    avant: str
    apres: str


class RemplacerPassageReponse(BaseModel):
    url: str
    url_apercu: str | None = None
    nom: str


@router.post("/reecrire-passage", response_model=ReecrirePassageReponse)
@limiteur.limit(_LIMITE_REECRITURE)
async def reecrire_passage(request: Request, payload: ReecrirePassagePayload, utilisateur=Depends(utilisateur_courant)):
    """Propose une réécriture du passage (plus court, plus simple, plus formel, ou selon la consigne libre de la
    personne) avec le modèle de la personne."""
    langue = _langue(request)
    try:
        texte = await asyncio.to_thread(
            proposer_reecriture,
            payload.texte,
            payload.action,
            payload.modele or "",
            payload.effort,
            langue,
            payload.consigne,
        )
    except ReecritureErreur as e:
        raise erreur_api(e.statut, e.code)
    return ReecrirePassageReponse(texte=texte)


@router.post("/remplacer-passage", response_model=RemplacerPassageReponse)
@limiteur.limit(_LIMITE_REMPLACEMENT)
async def remplacer_passage(request: Request, payload: RemplacerPassagePayload, utilisateur=Depends(utilisateur_courant)):
    """Remplace le passage dans le document Word et enregistre une nouvelle copie (l'ancienne reste intacte)."""
    try:
        resultat = await asyncio.to_thread(
            creer_version_modifiee, payload.url, payload.avant, payload.apres, getattr(utilisateur, "id", None)
        )
    except ReecritureErreur as e:
        raise erreur_api(e.statut, e.code)
    return RemplacerPassageReponse(**resultat)


# Classeurs Excel (19/12/2026) : une cellule est adressée par sa feuille et sa coordonnée, jamais par son texte.

class ReecrireCellulesPayload(BaseModel):
    textes: list[str] = Field(max_length=100)
    action: str
    modele: str | None = None
    effort: str | None = None
    consigne: str | None = None


class ReecrireCellulesReponse(BaseModel):
    textes: list[str]


class CelluleModifiee(BaseModel):
    cellule: str
    # Texte que la personne voit avant la modification : vérifié pour une cellule de texte, ignoré pour un nombre.
    avant: str | None = None
    apres: str


class RemplacerCellulesPayload(BaseModel):
    url: str
    feuille: str
    cellules: list[CelluleModifiee] = Field(max_length=100)


@router.post("/reecrire-cellules", response_model=ReecrireCellulesReponse)
@limiteur.limit(_LIMITE_REECRITURE)
async def reecrire_cellules(request: Request, payload: ReecrireCellulesPayload, utilisateur=Depends(utilisateur_courant)):
    """Propose une réécriture du texte de chaque cellule sélectionnée, avec le modèle de la personne."""
    langue = _langue(request)
    try:
        textes = await asyncio.to_thread(
            proposer_reecriture_cellules,
            payload.textes,
            payload.action,
            payload.modele or "",
            payload.effort,
            langue,
            payload.consigne,
        )
    except ReecritureErreur as e:
        raise erreur_api(e.statut, e.code)
    return ReecrireCellulesReponse(textes=textes)


@router.post("/remplacer-cellules", response_model=RemplacerPassageReponse)
@limiteur.limit(_LIMITE_REMPLACEMENT)
async def remplacer_cellules(request: Request, payload: RemplacerCellulesPayload, utilisateur=Depends(utilisateur_courant)):
    """Remplace les cellules dans le classeur Excel et enregistre une nouvelle copie (l'ancienne reste intacte)."""
    try:
        resultat = await asyncio.to_thread(
            creer_version_classeur_modifiee,
            payload.url,
            payload.feuille,
            [c.model_dump() for c in payload.cellules],
            getattr(utilisateur, "id", None),
        )
    except ReecritureErreur as e:
        raise erreur_api(e.statut, e.code)
    return RemplacerPassageReponse(**resultat)
