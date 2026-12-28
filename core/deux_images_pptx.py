"""Deux images (ou une image et un dessin) sur une même diapositive, sans jamais se chevaucher."""

from core import generation_pptx_riche as base

# Hauteur gardée au texte posé au dessus des deux images, en part de la zone libre.
_PART_TEXTE = 0.32


def concerne(visuels: list) -> bool:
    return len(visuels) == 2 and all(v["genre"] == "image" for v in visuels)


def _position(visuel: dict) -> str:
    return (visuel.get("reglages") or {}).get("position", "")


def dessiner(dessin, titre: str, flux: list, visuels: list, notes: str) -> None:
    """Côte à côte, ou l'une sous l'autre si les deux positions demandent « haut » et « bas ».

    Un texte court reste au dessus des images ; un texte long garde ses pages, avant celle des images."""
    params = base.PARAMETRES
    ecart = params["ecart_po"]
    premier, second = visuels
    positions = (_position(premier), _position(second))
    if positions[0] in ("droite", "bas") or positions[1] in ("gauche", "haut"):
        premier, second = second, premier
    empilees = set(positions) == {"haut", "bas"} and not flux

    hauteur = dessin.hauteur_libre(dessin.geometrie_titre(f"{titre} (10/10)".strip())[2])
    hauteur_texte = hauteur * _PART_TEXTE
    taille, pages = base._paginer(flux, dessin.zone, hauteur_texte) if flux else (0, [])
    texte_au_dessus = len(pages) == 1
    if flux and not texte_au_dessus:
        taille, pages = base._paginer(flux, dessin.zone, hauteur)
    else:
        pages = pages or [None]

    plan = list(pages) if texte_au_dessus or not flux else list(pages) + [None]
    for numero, page in enumerate(plan, start=1):
        suffixe = f" ({numero}/{len(plan)})" if len(plan) > 1 else ""
        diapositive, haut = dessin.entete(f"{titre}{suffixe}".strip())
        libre = dessin.hauteur_libre(haut)
        if page and texte_au_dessus:
            bloc = min(libre, hauteur_texte)
            dessin.flux(diapositive, page, dessin.marge, haut, dessin.zone, taille)
            haut, libre = haut + bloc + ecart, libre - bloc - ecart
        elif page:
            dessin.flux(diapositive, page, dessin.marge, haut, dessin.zone, taille)
        if numero == len(plan):
            if empilees:
                case = (libre - ecart) / 2
                dessin.visuel(diapositive, premier, dessin.marge, haut, dessin.zone, case)
                dessin.visuel(diapositive, second, dessin.marge, haut + case + ecart, dessin.zone, case)
            else:
                case = (dessin.zone - ecart) / 2
                dessin.visuel(diapositive, premier, dessin.marge, haut, case, libre)
                dessin.visuel(diapositive, second, dessin.marge + case + ecart, haut, case, libre)
        if notes and numero == 1:
            diapositive.notes_slide.notes_text_frame.text = notes
