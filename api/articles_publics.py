"""Articles publics (30/11/2026, demande de Bourama).

Un article (markdown, image de couverture, images dans le texte) est publié à titre individuel ou au nom d'un produit
public. La liste et le détail sont publics, sans compte. Publier, modifier, supprimer, envoyer des images exigent un
compte ; publier au nom d'un produit exige d'en être le créateur ou un rédacteur autorisé par e-mail. La logique est
dans core/articles_publics.py.
"""
from fastapi import APIRouter, Depends, File, Query, Request, UploadFile
from pydantic import BaseModel

from api.auth import utilisateur_courant, utilisateur_optionnel
from api.journal import journaliser
from api.permissions_hierarchie import _est_admin
from core import articles_publics
from core import config_articles_publics as cfg
from core import config_produits_publics as cfg_produits
from core.erreurs import erreur_api
from core.limitation_debit import limiteur

router = APIRouter(prefix="/api/articles-publics", tags=["articles_publics"])


class ProduitDeLArticle(BaseModel):
    id: str
    slug: str | None = None
    nom: str
    logo_url: str | None = None


class ArticlePublic(BaseModel):
    id: str
    slug: str
    titre: str
    contenu: str = ""
    couverture_chemin: str | None = None
    couverture_url: str | None = None
    produit: ProduitDeLArticle | None = None
    auteur_nom: str | None = None
    publie_le: str | None = None
    modifie_le: str | None = None
    est_a_moi: bool = False


class DonneesArticle(BaseModel):
    titre: str
    contenu: str = ""
    couverture_chemin: str | None = None
    produit_id: str | None = None


class ImageEnvoyee(BaseModel):
    chemin: str
    url: str | None = None


class ProduitOuEcrire(BaseModel):
    id: str
    slug: str | None = None
    nom: str
    logo_url: str | None = None
    createur: bool = False


class Redacteur(BaseModel):
    email: str
    ajoute_le: str | None = None


class DemandeRedacteur(BaseModel):
    email: str


class RetraitAdmin(BaseModel):
    motif: str = ""


def _email(utilisateur) -> str | None:
    return (getattr(utilisateur, "email", None) or "").strip().lower() or None


# Les routes fixes sont déclarées avant /{article_cle}, sinon "mes-articles" serait lu comme un nom d'article.
@router.get("", response_model=list[ArticlePublic])
def lister_articles(
    q: str | None = None,
    portee: str | None = None,
    produit: str | None = None,
    decalage: int = 0,
    limite: int = cfg.LISTE_LIMITE_DEFAUT,
    utilisateur=Depends(utilisateur_optionnel),
):
    """Liste publique, jamais de 401. portee : "tous" (défaut), "individuels" ou "produits". produit : slug ou
    identifiant d'un produit, pour ne voir que ses articles."""
    return articles_publics.lister(
        q or "", portee or "tous", produit or "", decalage, limite,
        utilisateur.id if utilisateur else None, _email(utilisateur) if utilisateur else None,
    )


@router.get("/mes-articles", response_model=list[ArticlePublic])
def mes_articles(utilisateur=Depends(utilisateur_courant)):
    return articles_publics.mes_articles(utilisateur.id, _email(utilisateur))


@router.get("/ecriture", response_model=list[ProduitOuEcrire])
def produits_ou_ecrire(utilisateur=Depends(utilisateur_courant)):
    """Produits au nom desquels je peux publier : les miens et ceux où je suis rédactrice ou rédacteur."""
    return articles_publics.produits_ou_ecrire(utilisateur.id, _email(utilisateur))


@router.post("/images", response_model=ImageEnvoyee, status_code=201)
@limiteur.limit(cfg.IMAGES_ENVOIS_LIMITE)
def envoyer_image(request: Request, fichier: UploadFile = File(...), utilisateur=Depends(utilisateur_courant)):
    octets = fichier.file.read(cfg_produits.IMAGE_TAILLE_MAX_OCTETS + 1)
    return articles_publics.envoyer_image(utilisateur.id, octets, fichier.content_type or "")


@router.get("/redacteurs/{produit_cle}", response_model=list[Redacteur])
def lister_redacteurs(produit_cle: str, utilisateur=Depends(utilisateur_courant)):
    """Rédacteurs d'un produit : visible seulement par son créateur."""
    return articles_publics.lister_redacteurs(produit_cle, utilisateur.id)


@router.post("/redacteurs/{produit_cle}", response_model=list[Redacteur])
@limiteur.limit("30/minute")
def ajouter_redacteur(request: Request, produit_cle: str, demande: DemandeRedacteur, utilisateur=Depends(utilisateur_courant)):
    liste = articles_publics.ajouter_redacteur(produit_cle, utilisateur.id, demande.email, _email(utilisateur))
    journaliser(action="produit.redacteur_ajoute", user_id=utilisateur.id, cible_type="produit_public", cible_id=produit_cle, request=request)
    return liste


@router.delete("/redacteurs/{produit_cle}", response_model=list[Redacteur])
@limiteur.limit("30/minute")
def retirer_redacteur(request: Request, produit_cle: str, email: str = Query(...), utilisateur=Depends(utilisateur_courant)):
    liste = articles_publics.retirer_redacteur(produit_cle, utilisateur.id, email)
    journaliser(action="produit.redacteur_retire", user_id=utilisateur.id, cible_type="produit_public", cible_id=produit_cle, request=request)
    return liste


@router.get("/produit/{produit_cle}/{article_cle}", response_model=ArticlePublic)
def obtenir_article_de_produit(produit_cle: str, article_cle: str, utilisateur=Depends(utilisateur_optionnel)):
    return articles_publics.obtenir(
        article_cle, produit_cle, utilisateur.id if utilisateur else None, _email(utilisateur) if utilisateur else None,
    )


@router.get("/{article_cle}", response_model=ArticlePublic)
def obtenir_article(article_cle: str, utilisateur=Depends(utilisateur_optionnel)):
    """Article individuel, par son nom d'adresse (ou son identifiant)."""
    return articles_publics.obtenir(
        article_cle, None, utilisateur.id if utilisateur else None, _email(utilisateur) if utilisateur else None,
    )


@router.post("", response_model=ArticlePublic, status_code=201)
@limiteur.limit("10/minute")
def publier_article(request: Request, donnees: DonneesArticle, utilisateur=Depends(utilisateur_courant)):
    article = articles_publics.publier(donnees.model_dump(), utilisateur.id, _email(utilisateur))
    journaliser(action="article.publie", user_id=utilisateur.id, cible_type="article_public", cible_id=article["id"], request=request)
    return article


@router.put("/{article_id}", response_model=ArticlePublic)
@limiteur.limit("30/minute")
def modifier_article(request: Request, article_id: str, donnees: DonneesArticle, utilisateur=Depends(utilisateur_courant)):
    return articles_publics.modifier(article_id, donnees.model_dump(), utilisateur.id, _email(utilisateur))


@router.delete("/{article_id}", status_code=204)
def supprimer_article(request: Request, article_id: str, utilisateur=Depends(utilisateur_courant)):
    articles_publics.supprimer(article_id, utilisateur.id)
    journaliser(action="article.supprime", user_id=utilisateur.id, cible_type="article_public", cible_id=article_id, request=request)


@router.post("/{article_id}/retirer-admin", status_code=204)
def retirer_article_admin(request: Request, article_id: str, payload: RetraitAdmin, utilisateur=Depends(utilisateur_courant)):
    """Retrait par un administrateur, sans passer par un signalement."""
    if not _est_admin(utilisateur.id):
        raise erreur_api(403, "PAS_LE_DROIT_ADMIN")
    articles_publics.retirer_par_admin(article_id, payload.motif)
    journaliser(
        action="article.retire_admin", user_id=utilisateur.id, cible_type="article_public", cible_id=article_id,
        details={"motif": payload.motif.strip()}, request=request,
    )
