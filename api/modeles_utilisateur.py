"""
Mes modeles (21/12/2026, demande de Bourama) : les modeles Word, PowerPoint et Excel que la personne fournit pour
que ses documents reprennent sa charte. Etapes 1 et 2 : stockage, routes, analyse. Le branchement dans les
generateurs de documents (Word, puis Excel ; PowerPoint accepte deja url_modele) est une etape suivante.

- Le fichier vit dans R2 (bucket logique "modeles-utilisateur"), la ligne dans public.modeles_utilisateur.
- A l'ajout et au remplacement, core/analyse_modele.py verifie le fichier et calcule ce que Classinus en a compris.
- Un seul modele par defaut par personne et par format (index unique partiel, voir la migration).
- Tout est limite a la personne connectee : aucune route ne prend un user_id en parametre.
- Aucun plafond de taille, comme la bibliotheque (decision du 23/09/2026) ; la protection est le controle de
  l'archive dans core/analyse_modele.py (taille depliee, rapport de compression).
"""
import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Literal, Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import Response
from postgrest.exceptions import APIError
from pydantic import BaseModel, Field

from api.auth import utilisateur_courant, supabase
from api.journal import journaliser
from core import stockage_r2
from core.analyse_modele import (
    ErreurModeleUtilisateur, analyser, extension_de, format_depuis_nom, VERSION_ANALYSE,
)
from core.erreurs import erreur_api
from core.limitation_debit import limiteur

router = APIRouter(prefix="/api/modeles", tags=["modeles"])

TABLE = "modeles_utilisateur"
BUCKET = "modeles-utilisateur"
FormatModele = Literal["word", "powerpoint", "excel"]

# Colonnes renvoyees en liste : jamais le chemin de stockage interne, et sans l'analyse (lourde) sauf en detail.
_COLONNES_LISTE = "id,nom,format,nom_fichier,extension,taille_octets,par_defaut,usage_auto,created_at,updated_at"
_COLONNES_DETAIL = _COLONNES_LISTE + ",analyse_fichier,version_analyse"

_TYPES_MIME = {
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".dotx": "application/vnd.openxmlformats-officedocument.wordprocessingml.template",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".potx": "application/vnd.openxmlformats-officedocument.presentationml.template",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".xltx": "application/vnd.openxmlformats-officedocument.spreadsheetml.template",
}


def _maintenant() -> str:
    return datetime.now(timezone.utc).isoformat()


class ModificationModele(BaseModel):
    nom: Optional[str] = Field(default=None)
    par_defaut: Optional[bool] = None
    usage_auto: Optional[bool] = None


def _nom_fichier_propre(nom: Optional[str]) -> str:
    """Dernier segment seulement, / et \\ compris : jamais un chemin entier (meme filet que la bibliotheque)."""
    return (nom or "modele").replace("\\", "/").rsplit("/", 1)[-1].strip() or "modele"


def _nom_valide(nom: Optional[str], secours: str) -> str:
    texte = (nom if nom is not None else secours).strip()
    if not 1 <= len(texte) <= 120:
        raise erreur_api(400, "MODELE_NOM_INVALIDE")
    return texte


def _ligne_du_modele(user_id: str, modele_id: str, colonnes: str) -> dict:
    """Le modele s'il appartient a la personne, sinon 404 (un identifiant d'un autre compte ne revele rien)."""
    try:
        uuid.UUID(modele_id)
    except ValueError:
        raise erreur_api(404, "MODELE_INTROUVABLE")
    reponse = supabase.table(TABLE).select(colonnes).eq("id", modele_id).eq("user_id", user_id).limit(1).execute()
    if not reponse.data:
        raise erreur_api(404, "MODELE_INTROUVABLE")
    return reponse.data[0]


def _analyser_ou_erreur(format_modele: str, contenu: bytes) -> dict:
    try:
        return analyser(format_modele, contenu)
    except ErreurModeleUtilisateur as e:
        raise erreur_api(400, e.code, **e.params)


def _ranger(user_id: str, extension: str, contenu: bytes) -> str:
    chemin = f"{user_id}/{uuid.uuid4().hex}{extension}"
    try:
        stockage_r2.from_(BUCKET).upload(chemin, contenu, {"content-type": _TYPES_MIME.get(extension, "application/octet-stream")})
    except Exception:
        raise erreur_api(502, "MODELE_STOCKAGE_ECHEC")
    return chemin


def _retirer_du_stockage(chemin: str) -> None:
    try:
        stockage_r2.from_(BUCKET).remove([chemin])
    except Exception as e:
        logging.error(f"ERREUR modele (suppression R2 {chemin}) : {e}")


@router.get("")
def lister_modeles(format: Optional[FormatModele] = None, utilisateur=Depends(utilisateur_courant)):
    requete = supabase.table(TABLE).select(_COLONNES_LISTE).eq("user_id", utilisateur.id)
    if format:
        requete = requete.eq("format", format)
    return {"modeles": requete.order("created_at", desc=True).execute().data or []}


@router.get("/{modele_id}")
def detail_modele(modele_id: str, utilisateur=Depends(utilisateur_courant)):
    return _ligne_du_modele(utilisateur.id, modele_id, _COLONNES_DETAIL)


@router.post("", status_code=201)
@limiteur.limit("30/minute")
async def ajouter_modele(
    request: Request,
    fichier: UploadFile = File(...),
    nom: Optional[str] = Form(None),
    utilisateur=Depends(utilisateur_courant),
):
    nom_fichier = _nom_fichier_propre(fichier.filename)
    format_modele = format_depuis_nom(nom_fichier)
    if not format_modele:
        raise erreur_api(400, "MODELE_FORMAT_NON_SUPPORTE")
    contenu = await fichier.read()
    nom_final = _nom_valide(nom if (nom or "").strip() else None, nom_fichier.rsplit(".", 1)[0] or nom_fichier)
    analyse = await asyncio.to_thread(_analyser_ou_erreur, format_modele, contenu)

    extension = extension_de(nom_fichier)
    chemin = await asyncio.to_thread(_ranger, utilisateur.id, extension, contenu)
    try:
        reponse = await asyncio.to_thread(
            lambda: supabase.table(TABLE).insert({
                "user_id": utilisateur.id, "nom": nom_final, "format": format_modele, "nom_fichier": nom_fichier,
                "extension": extension, "type_mime": _TYPES_MIME.get(extension), "taille_octets": len(contenu),
                "chemin_stockage": chemin, "analyse_fichier": analyse, "version_analyse": VERSION_ANALYSE,
            }).execute()
        )
    except Exception as e:
        # La ligne n'existe pas : le fichier range juste avant ne doit pas rester orphelin.
        await asyncio.to_thread(_retirer_du_stockage, chemin)
        logging.error(f"ERREUR modele (insertion) : {e}")
        raise erreur_api(500, "MODELE_STOCKAGE_ECHEC")
    ligne = reponse.data[0]
    journaliser(action="modele.ajoute", user_id=utilisateur.id, cible_type="modele", cible_id=ligne["id"],
                details={"format": format_modele, "extension": extension}, request=request)
    ligne.pop("chemin_stockage", None)
    return ligne


@router.patch("/{modele_id}")
def modifier_modele(modele_id: str, corps: ModificationModele, request: Request, utilisateur=Depends(utilisateur_courant)):
    if corps.nom is None and corps.par_defaut is None and corps.usage_auto is None:
        raise erreur_api(400, "AUCUNE_MODIFICATION_FOURNIE")
    ligne = _ligne_du_modele(utilisateur.id, modele_id, "id,format,par_defaut,usage_auto")
    changements: dict = {}
    if corps.nom is not None:
        changements["nom"] = _nom_valide(corps.nom, "")
    if corps.usage_auto is not None:
        changements["usage_auto"] = corps.usage_auto
    if corps.par_defaut is not None:
        changements["par_defaut"] = corps.par_defaut
        if corps.par_defaut:
            # Un seul par defaut par format : on retire l'ancien avant de poser le nouveau (l'index unique garde la regle).
            supabase.table(TABLE).update({"par_defaut": False}).eq("user_id", utilisateur.id) \
                .eq("format", ligne["format"]).eq("par_defaut", True).neq("id", modele_id).execute()
        else:
            # Sans modele par defaut, l'usage automatique n'a plus de sens.
            changements["usage_auto"] = False
    changements["updated_at"] = _maintenant()
    try:
        reponse = supabase.table(TABLE).update(changements).eq("id", modele_id).eq("user_id", utilisateur.id).execute()
    except APIError as e:
        if getattr(e, "code", None) == "23505":
            raise erreur_api(409, "MODELE_DEFAUT_CONFLIT")
        raise
    if not reponse.data:
        raise erreur_api(404, "MODELE_INTROUVABLE")
    journaliser(action="modele.modifie", user_id=utilisateur.id, cible_type="modele", cible_id=modele_id,
                details={cle: v for cle, v in changements.items() if cle != "updated_at"}, request=request)
    return _ligne_du_modele(utilisateur.id, modele_id, _COLONNES_LISTE)


@router.put("/{modele_id}/fichier")
@limiteur.limit("30/minute")
async def remplacer_fichier_modele(
    request: Request, modele_id: str, fichier: UploadFile = File(...), utilisateur=Depends(utilisateur_courant),
):
    ligne = await asyncio.to_thread(_ligne_du_modele, utilisateur.id, modele_id, "id,format,chemin_stockage")
    nom_fichier = _nom_fichier_propre(fichier.filename)
    format_modele = format_depuis_nom(nom_fichier)
    if not format_modele:
        raise erreur_api(400, "MODELE_FORMAT_NON_SUPPORTE")
    if format_modele != ligne["format"]:
        raise erreur_api(400, "MODELE_FORMAT_DIFFERENT")
    contenu = await fichier.read()
    analyse = await asyncio.to_thread(_analyser_ou_erreur, format_modele, contenu)
    extension = extension_de(nom_fichier)
    nouveau_chemin = await asyncio.to_thread(_ranger, utilisateur.id, extension, contenu)
    try:
        reponse = await asyncio.to_thread(
            lambda: supabase.table(TABLE).update({
                "nom_fichier": nom_fichier, "extension": extension, "type_mime": _TYPES_MIME.get(extension),
                "taille_octets": len(contenu), "chemin_stockage": nouveau_chemin, "analyse_fichier": analyse,
                "version_analyse": VERSION_ANALYSE, "updated_at": _maintenant(),
            }).eq("id", modele_id).eq("user_id", utilisateur.id).execute()
        )
    except Exception as e:
        await asyncio.to_thread(_retirer_du_stockage, nouveau_chemin)
        logging.error(f"ERREUR modele (remplacement) : {e}")
        raise erreur_api(500, "MODELE_STOCKAGE_ECHEC")
    if not reponse.data:
        await asyncio.to_thread(_retirer_du_stockage, nouveau_chemin)
        raise erreur_api(404, "MODELE_INTROUVABLE")
    await asyncio.to_thread(_retirer_du_stockage, ligne["chemin_stockage"])
    journaliser(action="modele.fichier_remplace", user_id=utilisateur.id, cible_type="modele", cible_id=modele_id,
                details={"format": format_modele}, request=request)
    return await asyncio.to_thread(_ligne_du_modele, utilisateur.id, modele_id, _COLONNES_DETAIL)


@router.get("/{modele_id}/fichier")
def telecharger_modele(modele_id: str, utilisateur=Depends(utilisateur_courant)):
    ligne = _ligne_du_modele(utilisateur.id, modele_id, "nom_fichier,extension,chemin_stockage")
    try:
        contenu = stockage_r2.from_(BUCKET).download(ligne["chemin_stockage"])
    except Exception:
        raise erreur_api(404, "MODELE_INTROUVABLE")
    nom = quote(ligne["nom_fichier"])
    return Response(
        content=contenu, media_type=_TYPES_MIME.get(ligne["extension"], "application/octet-stream"),
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{nom}"},
    )


@router.delete("/{modele_id}")
def supprimer_modele(modele_id: str, request: Request, utilisateur=Depends(utilisateur_courant)):
    ligne = _ligne_du_modele(utilisateur.id, modele_id, "id,format,chemin_stockage")
    supabase.table(TABLE).delete().eq("id", modele_id).eq("user_id", utilisateur.id).execute()
    _retirer_du_stockage(ligne["chemin_stockage"])
    journaliser(action="modele.supprime", user_id=utilisateur.id, cible_type="modele", cible_id=modele_id,
                details={"format": ligne["format"]}, request=request)
    return {"ok": True}
