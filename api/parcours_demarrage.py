"""Parcours de démarrage (17/12/2026, demande de Bourama).

Une seule route : POST /api/parcours-demarrage/profil écrit le prénom et les usages de la personne
dans son fichier de mémoire vous/Profil (voir core/parcours_demarrage.py). L'état du parcours
(étape en cours, étapes passées) vit sur le profil, via PATCH /api/profiles/me. Les règles et les
styles passent par les routes de Configuration existantes.
"""

import logging
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from api.auth import utilisateur_courant
from core import parcours_demarrage
from core.erreurs import erreur_api

router = APIRouter(prefix="/api/parcours-demarrage", tags=["parcours_demarrage"])


class ProfilDemarragePayload(BaseModel):
    prenom: Optional[str] = Field(default=None, max_length=200)
    usages: list[str] = Field(default_factory=list, max_length=20)
    precision: Optional[str] = Field(default=None, max_length=1000)
    # Langue de l'interface : les lignes de la mémoire sont écrites dans cette langue.
    langue: Literal["fr", "en"] = "fr"


@router.post("/profil")
def enregistrer_profil_demarrage(payload: ProfilDemarragePayload, utilisateur=Depends(utilisateur_courant)):
    succes, message = parcours_demarrage.enregistrer_profil(
        utilisateur.id, payload.prenom, payload.usages, payload.precision, payload.langue
    )
    if not succes:
        logging.error(f"ERREUR parcours démarrage (profil, user {utilisateur.id}) : {message}")
        raise erreur_api(500, "PARCOURS_PROFIL_ECHEC")
    return {"ok": True}
