"""
Capacites des modeles du selecteur (14/12/2026, demande de Bourama).

Chaque modele de la table modeles_llm porte quatre capacites : voit_images, voit_videos,
entend_audio, appelle_outils. Elles sont verifiees AVANT l'ajout du modele (voir
scripts/verifier_capacites_modele.py) puis lues avec le reste de la configuration des modeles
(core/fournisseurs_llm.py, cache d'une minute).

Regles :
- true veut dire verifie et capable. false veut dire verifie et incapable. Absent veut dire pas
  encore verifie, ce qui est traite comme incapable : on ne suppose jamais une capacite.
- Gemini reste le lecteur de secours. Quand le modele choisi ne sait pas lire un media, Gemini le
  lit et passe la description, comme avant ce chantier.
"""

try:
    import fournisseurs_llm
except ImportError:
    from core import fournisseurs_llm

CAPACITES = ("voit_images", "voit_videos", "entend_audio", "appelle_outils")

# Type de media joint, vers la capacite que le modele doit avoir pour le lire lui-meme.
CAPACITE_PAR_MEDIA = {"image": "voit_images", "video": "voit_videos", "audio": "entend_audio"}

LECTEUR_MODELE = "modele"
LECTEUR_SECOURS = "gemini"


def _entree_du_modele(modele_id):
    for paliers in fournisseurs_llm._config_modeles()["modeles"].values():
        for info in paliers.values():
            if info["id"] == modele_id:
                return info
    return None


def capacites_du_modele(modele_id):
    """{capacite: True, False ou None}. None : modele inconnu ou capacite pas encore verifiee."""
    entree = _entree_du_modele(modele_id) or {}
    verifiees = entree.get("capacites") or {}
    return {capacite: verifiees.get(capacite) for capacite in CAPACITES}


def modele_sait(modele_id, capacite):
    """Vrai seulement si la capacite a ete verifiee et vaut true. Jamais de supposition."""
    if capacite not in CAPACITES:
        raise ValueError(f"capacite inconnue : {capacite}")
    return capacites_du_modele(modele_id)[capacite] is True


def lecteur_du_media(modele_id, type_media):
    """
    Qui lit un media joint : LECTEUR_MODELE si le modele choisi sait le lire lui-meme, sinon
    LECTEUR_SECOURS (Gemini). `type_media` : image, video ou audio.
    """
    capacite = CAPACITE_PAR_MEDIA.get(type_media)
    if capacite is None:
        raise ValueError(f"type de media inconnu : {type_media}")
    if modele_id and modele_sait(modele_id, capacite):
        return LECTEUR_MODELE
    return LECTEUR_SECOURS


def modeles_non_verifies():
    """Identifiants des modeles actifs dont au moins une capacite n'a pas ete verifiee."""
    ids = []
    for paliers in fournisseurs_llm._config_modeles()["modeles"].values():
        for info in paliers.values():
            verifiees = info.get("capacites") or {}
            if any(verifiees.get(capacite) is None for capacite in CAPACITES):
                ids.append(info["id"])
    return ids
