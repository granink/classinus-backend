"""Réglages des articles publics (30/11/2026, demande de Bourama).

Toutes les limites sont ici et peuvent être changées par variable d'environnement. Un article est publié tout de suite
par n'importe quel compte (à titre individuel) ou par le créateur d'un produit et ses rédacteurs (au nom du produit),
puis retiré après signalement : ces plafonds limitent les abus sans validation préalable.
"""
import os


def _entier_env(nom: str, defaut: int) -> int:
    try:
        return int(os.getenv(nom, "") or defaut)
    except ValueError:
        return defaut


# Les images des articles vivent dans le même bucket que celles des produits, mais dans leur propre dossier
# (articles/<id du compte>/), pour que le nettoyage des images de produits ne les efface jamais.
BUCKET_IMAGES = "images-publiques"
DOSSIER_IMAGES = "articles"

TITRE_MIN, TITRE_MAX = 3, 120
CONTENU_MAX = _entier_env("ARTICLES_PUBLICS_CONTENU_MAX", 50000)
SLUG_MAX = 60
# Adresses qui ne peuvent jamais être un slug d'article (routes fixes ou mots réservés).
SLUGS_RESERVES = {"mes-articles", "placeholder", "images", "ecriture", "produit", "redacteurs"}

ARTICLES_PAR_COMPTE_MAX = _entier_env("ARTICLES_PUBLICS_PAR_COMPTE_MAX", 200)
IMAGES_PAR_ARTICLE_MAX = _entier_env("ARTICLES_PUBLICS_IMAGES_PAR_ARTICLE_MAX", 30)
REDACTEURS_PAR_PRODUIT_MAX = _entier_env("ARTICLES_PUBLICS_REDACTEURS_MAX", 20)

# Images : mêmes limites de poids et de largeur que les produits (voir core/config_produits_publics.py).
IMAGES_ENVOIS_LIMITE = os.getenv("ARTICLES_PUBLICS_IMAGES_LIMITE", "60/minute")
IMAGES_ORPHELINES_DELAI_HEURES = _entier_env("ARTICLES_PUBLICS_IMAGES_ORPHELINES_DELAI_H", 24)
IMAGES_ORPHELINES_INTERVALLE_S = _entier_env("ARTICLES_PUBLICS_IMAGES_ORPHELINES_INTERVALLE_S", 3600)

# Liste publique.
LISTE_LIMITE_DEFAUT = 24
LISTE_LIMITE_MAX = 60
RECHERCHE_MOTS_MAX = 5

# Portées de la liste : tous les articles, seulement les individuels, seulement ceux publiés au nom d'un produit.
PORTEES = ("tous", "individuels", "produits")
