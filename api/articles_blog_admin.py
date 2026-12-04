"""Routes admin d'écriture du blog public (03/12/2026, demande de Bourama).

Réservées aux comptes profiles.role = 'admin'. Toute la logique vit dans core/articles_blog.py. Aucune route ici
n'est publique : les visiteurs lisent les articles publiés directement dans la table, avec la clé publique.
"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, Request, UploadFile
from pydantic import BaseModel

from api.auth import utilisateur_courant
from api.permissions_hierarchie import _est_admin
from core import articles_blog
from core.erreurs import erreur_api
from core.limitation_debit import limiteur

router_articles_blog_admin = APIRouter(prefix="/api/admin/blog", tags=["blog-admin"])


def _exige_admin(utilisateur):
    if not _est_admin(utilisateur.id):
        raise erreur_api(403, "PAS_LE_DROIT_ADMIN")


class ArticleBlogPayload(BaseModel):
    """Création : slug et les six textes sont requis. Modification : seuls les champs envoyés changent."""

    slug: Optional[str] = None
    statut: Optional[str] = None
    publie_le: Optional[datetime] = None
    parent_id: Optional[str] = None
    ordre: Optional[int] = None
    titre_fr: Optional[str] = None
    titre_en: Optional[str] = None
    resume_fr: Optional[str] = None
    resume_en: Optional[str] = None
    contenu_fr: Optional[str] = None
    contenu_en: Optional[str] = None
    image_couverture_url: Optional[str] = None
    image_couverture_sombre_url: Optional[str] = None
    image_couverture_alt_fr: Optional[str] = None
    image_couverture_alt_en: Optional[str] = None


def _champs_envoyes(payload: ArticleBlogPayload) -> dict:
    lire = getattr(payload, "model_dump", None) or payload.dict
    return lire(exclude_unset=True)


@router_articles_blog_admin.get("")
@limiteur.limit("60/minute")
def lister_articles_blog(request: Request, utilisateur=Depends(utilisateur_courant)):
    """Tous les articles, brouillons compris, sans leur texte complet."""
    _exige_admin(utilisateur)
    return {"articles": articles_blog.lister()}


@router_articles_blog_admin.post("/images")
@limiteur.limit("30/minute")
async def envoyer_couverture_blog(request: Request, fichier: UploadFile = File(...), utilisateur=Depends(utilisateur_courant)):
    """Envoie une image de couverture dans R2 et renvoie son adresse complète, à mettre dans l'article."""
    _exige_admin(utilisateur)
    octets = await fichier.read(articles_blog.IMAGE_TAILLE_MAX_OCTETS + 1)
    return articles_blog.envoyer_image(octets, fichier.content_type or "")


@router_articles_blog_admin.get("/{article_id}")
@limiteur.limit("60/minute")
def lire_article_blog(request: Request, article_id: str, utilisateur=Depends(utilisateur_courant)):
    _exige_admin(utilisateur)
    return articles_blog.lire(article_id)


@router_articles_blog_admin.post("")
@limiteur.limit("30/minute")
def creer_article_blog(request: Request, payload: ArticleBlogPayload, utilisateur=Depends(utilisateur_courant)):
    _exige_admin(utilisateur)
    return articles_blog.creer(_champs_envoyes(payload))


@router_articles_blog_admin.patch("/{article_id}")
@limiteur.limit("60/minute")
def modifier_article_blog(request: Request, article_id: str, payload: ArticleBlogPayload, utilisateur=Depends(utilisateur_courant)):
    _exige_admin(utilisateur)
    return articles_blog.modifier(article_id, _champs_envoyes(payload))
