"""Images des articles publics : envoi par l'auteur (couverture et images du texte), 30/11/2026.

Même traitement que les images de produits (lecture puis réécriture en JPEG ou PNG propre, réduction de la largeur),
rangées dans articles/<id du compte>/ du bucket R2. Une image est « rattachée » quand l'adresse de son fichier
apparaît dans la couverture ou dans le texte (markdown) d'un article du compte ; sinon elle est effacée après le
délai de grâce (formulaire abandonné, image remplacée).
"""
import logging
import re
import time
import threading
import uuid
from datetime import datetime, timedelta, timezone

from PIL import Image

from core import config_articles_publics as cfg
from core import config_produits_publics as cfg_produits
from core import stockage_r2
from core.erreurs import erreur_api
from core.images_produits_publics import _encoder, _ouvrir

_dernier_nettoyage: dict[str, float] = {}
_verrou_nettoyage = threading.Lock()


def dossier_images(auteur_id: str) -> str:
    return f"{cfg.DOSSIER_IMAGES}/{auteur_id}/"


def url_image(chemin: str | None) -> str | None:
    if not chemin:
        return None
    return stockage_r2.from_(cfg.BUCKET_IMAGES).get_public_url(chemin)


def chemin_a_moi(chemin: str, auteur_id: str) -> bool:
    return bool(chemin) and ".." not in chemin and chemin.startswith(dossier_images(auteur_id))


def chemins_dans_texte(contenu: str, auteur_id: str) -> set[str]:
    """Chemins d'images du compte cités dans un texte markdown (adresse publique ou chemin brut)."""
    motif = re.compile(rf"{re.escape(dossier_images(auteur_id))}[0-9a-f]{{32}}\.(?:jpg|png)")
    return set(motif.findall(contenu or ""))


def supprimer_fichiers(chemins) -> None:
    stockage = stockage_r2.from_(cfg.BUCKET_IMAGES)
    for chemin in chemins:
        try:
            stockage.remove([chemin])
        except Exception as e:
            logging.warning(f"ARTICLE : image {chemin} non supprimée : {e}")


def nettoyer_images_orphelines(auteur_id: str, rattachees: set[str]) -> int:
    """Efface les images du compte qu'aucun de ses articles n'utilise et qui ont plus que le délai de grâce.
    Ne se relance pas avant l'intervalle des réglages ; un échec ne gêne jamais l'envoi qui l'a déclenché."""
    maintenant = time.monotonic()
    with _verrou_nettoyage:
        precedent = _dernier_nettoyage.get(auteur_id)
        if precedent is not None and maintenant - precedent < cfg.IMAGES_ORPHELINES_INTERVALLE_S:
            return 0
        _dernier_nettoyage[auteur_id] = maintenant
    try:
        limite = datetime.now(timezone.utc) - timedelta(hours=cfg.IMAGES_ORPHELINES_DELAI_HEURES)
        presentes = stockage_r2.from_(cfg.BUCKET_IMAGES).lister_avec_dates(dossier_images(auteur_id))
        orphelines = [chemin for chemin, date in presentes if chemin not in rattachees and date < limite]
        supprimer_fichiers(orphelines)
        return len(orphelines)
    except Exception as e:
        logging.warning(f"ARTICLE : nettoyage des images orphelines du compte {auteur_id} impossible : {e}")
        return 0


def envoyer_image(auteur_id: str, octets: bytes, type_mime: str, rattachees) -> dict:
    """Range une image pour ce compte. `rattachees` est une fonction sans argument qui renvoie les chemins déjà
    utilisés par les articles du compte (appelée seulement si le nettoyage doit tourner)."""
    if type_mime not in cfg_produits.TYPES_IMAGE_ACCEPTES:
        raise erreur_api(415, "PRODUIT_IMAGE_TYPE_INVALIDE")
    image = _ouvrir(octets)
    if image.width > cfg_produits.IMAGE_LARGEUR_MAX:
        hauteur = round(image.height * cfg_produits.IMAGE_LARGEUR_MAX / image.width)
        image = image.resize((cfg_produits.IMAGE_LARGEUR_MAX, hauteur), Image.LANCZOS)
    contenu, extension, mime = _encoder(image)
    chemin = f"{dossier_images(auteur_id)}{uuid.uuid4().hex}.{extension}"
    try:
        stockage_r2.from_(cfg.BUCKET_IMAGES).upload(chemin, contenu, {"content-type": mime})
    except Exception:
        raise erreur_api(500, "PRODUIT_IMAGE_ENVOI_ECHEC")
    try:
        nettoyer_images_orphelines(auteur_id, rattachees() | {chemin})
    except Exception as e:
        logging.warning(f"ARTICLE : nettoyage non lancé pour {auteur_id} : {e}")
    return {"chemin": chemin, "url": url_image(chemin)}


def supprimer_toutes_les_images(auteur_id: str) -> None:
    """Efface le dossier d'images d'un compte (suppression du compte, voir core/purge_compte.py)."""
    stockage = stockage_r2.from_(cfg.BUCKET_IMAGES)
    try:
        chemins = stockage.lister(dossier_images(auteur_id))
        for debut in range(0, len(chemins), 500):
            stockage.remove(chemins[debut:debut + 500])
    except Exception as e:
        logging.error(f"ERREUR PURGE (images articles du compte {auteur_id}) : {e}")
