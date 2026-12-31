"""Diapositive de chiffres clés : des cartes où tous les chiffres ont la même taille.

L'unité (TND, %, mois) est écrite plus petit pour que le nombre reste grand, et le libellé
suit la valeur dans la même zone de texte : il se place juste dessous, sans trou ni
chevauchement, même quand la valeur passe sur deux lignes.
"""
import math
import re

from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from core.couleurs_documents import melange
from core.style_rapport_pptx import sans_ombre

# Un nombre, puis une unité courte et sans chiffre : collée seulement si c'est un symbole (12%, 40€).
_VALEUR_AVEC_UNITE = re.compile(
    r"^(?P<nombre>[+\-−~]?\d(?:[\d\s.,]*\d)?)(?P<unite>\s*[%‰€$£]|\s+[^\d\s][^\d]{0,11})$"
)


_PROPORTION = re.compile(r"^~?\s*(\d{1,3}(?:[.,]\d+)?)\s*%$")


def proportion(valeur: str):
    """La part d'un tout (0 à 100) écrite par la valeur, sinon None : "+38 %" est une variation, pas une part."""
    trouve = _PROPORTION.match(valeur.strip())
    part = float(trouve[1].replace(",", ".")) if trouve else None
    return part if part is not None and part <= 100 else None


def couper_unite(valeur: str) -> tuple:
    """("9 500", " TND") ; une valeur sans unité reconnue reste entière : ("24h/24", "")."""
    trouve = _VALEUR_AVEC_UNITE.match(valeur)
    if not trouve:
        return valeur, ""
    return trouve["nombre"], " " + trouve["unite"].strip()


def _taille_unite(taille: int, parametres: dict) -> int:
    return min(taille, max(parametres["taille_unite_min_pt"], round(taille * parametres["part_unite_chiffre"])))


def _lignes_valeur(valeur: str, taille: int, largeur_po: float, parametres: dict) -> int:
    """Lignes prises par la valeur en gras : les espaces et la ponctuation sont plus étroits que les chiffres."""
    nombre, unite = couper_unite(valeur)

    def largeur(texte: str, corps: int) -> float:
        return sum(0.28 if c.isspace() or c in ".,'" else 0.6 for c in texte) * corps

    total = largeur(nombre, taille) + largeur(unite, _taille_unite(taille, parametres))
    return max(1, math.ceil(total / (largeur_po * 72)))


def carte(dessin, diapositive, x, y, largeur, hauteur) -> None:
    """Fond d'une carte, dans la forme du langage visuel (plat : bande à gauche)."""
    t = dessin.theme
    teinte = melange(t["fond"], t["accent"], 0.12)
    genre = dessin.lang["cartes"] if dessin.struct else "plat"
    if genre == "arrondi":
        carte = dessin.forme(diapositive, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, largeur, hauteur, teinte)
        carte.adjustments[0] = 0.12
    elif genre == "filet":
        sans_ombre(dessin.forme(diapositive, MSO_SHAPE.RECTANGLE, x, y, largeur, 0.012, melange(t["fond"], t["texte"], 0.25)))
    elif genre == "contour":
        dessin._contour(diapositive, x, y, largeur, hauteur, t["accent"], 1.75)
    elif genre == "haut":
        dessin.forme(diapositive, MSO_SHAPE.RECTANGLE, x, y, largeur, hauteur, teinte)
        dessin.forme(diapositive, MSO_SHAPE.RECTANGLE, x, y, largeur, 0.09, t["accent"])
    else:
        dessin.forme(diapositive, MSO_SHAPE.RECTANGLE, x, y, largeur, hauteur, teinte)
        dessin.forme(diapositive, MSO_SHAPE.RECTANGLE, x, y, 0.09, hauteur, t["accent"])


def dessiner(dessin, titre: str, chiffres: list, notes: str, parametres: dict, lignes_necessaires):
    """Chiffres clés en grandes cartes. chiffres : [(valeur, libellé)]."""
    t = dessin.theme
    diapositive, haut = dessin.entete(titre)
    n = len(chiffres)
    maximum = parametres["chiffres_par_ligne_max"]
    par_ligne = n if n <= maximum else math.ceil(n / 2)
    rangees = math.ceil(n / par_ligne)
    ecart = 0.3
    largeur = (dessin.zone - ecart * (par_ligne - 1)) / par_ligne
    libre = dessin.hauteur_libre(haut)
    hauteur = min(2.8, (libre - ecart * (rangees - 1)) / rangees)
    debut = haut + max(0.0, (libre - (rangees * hauteur + ecart * (rangees - 1))) / 2)
    interieur = largeur - 0.5
    interligne = parametres["interligne"]

    # Une seule taille pour toutes les valeurs : la plus grande où chacune tient sur une ligne.
    tailles = parametres["tailles_chiffre_pt"]
    taille = next((s for s in tailles
                   if all(_lignes_valeur(v, s, interieur, parametres) <= 1 for v, _ in chiffres)), tailles[-1])
    haut_valeur = max(_lignes_valeur(v, taille, interieur, parametres) for v, _ in chiffres) * taille * interligne / 72

    def haut_libelles(corps: int) -> float:
        return max(lignes_necessaires(l, corps, interieur) for _, l in chiffres) * corps * interligne / 72

    tailles_libelle = parametres["tailles_libelle_pt"]
    taille_libelle = next((s for s in tailles_libelle if haut_valeur + haut_libelles(s) <= hauteur - 0.3),
                          tailles_libelle[-1])
    # Même marge dans toutes les cartes : les valeurs restent alignées.
    marge = max(0.1, (hauteur - haut_valeur - haut_libelles(taille_libelle) - 0.1) / 2)

    for rang, (valeur, libelle) in enumerate(chiffres):
        x = dessin.marge + (rang % par_ligne) * (largeur + ecart)
        y = debut + (rang // par_ligne) * (hauteur + ecart)
        carte(dessin, diapositive, x, y, largeur, hauteur)
        _, cadre = dessin.zone_texte(diapositive, x + 0.3, y + marge, interieur, hauteur - marge - 0.05)
        cadre.margin_top = cadre.margin_bottom = Inches(0.05)
        nombre, unite = couper_unite(valeur)
        paragraphe = cadre.paragraphs[0]
        paragraphe.space_after = Pt(0)
        for texte, corps in ((nombre, taille), (unite, _taille_unite(taille, parametres))):
            if texte:
                execution = paragraphe.add_run()
                execution.text = texte
                dessin.style(execution, corps, t["principale"], True, t["police_titre"])
        if libelle:
            execution = cadre.add_paragraph().add_run()
            execution.text = libelle
            dessin.style(execution, taille_libelle)
    if notes:
        diapositive.notes_slide.notes_text_frame.text = notes
    return diapositive


def seul(dessin, titre: str, chiffre: tuple, notes: str, couleur: str, gras: bool):
    """Un seul chiffre sur la page : très grand, au milieu, son libellé juste dessous."""
    valeur, libelle = chiffre
    diapositive, haut = dessin.entete(titre)
    libre = dessin.hauteur_libre(haut)
    nombre, unite = couper_unite(valeur.strip())
    # Espaces insécables : un nombre ne se coupe jamais à ses milliers.
    nombre, unite = nombre.replace(" ", "\u00a0"), unite.replace(" ", "\u00a0")
    largeur_em = 0.62 * len(nombre) + 0.35 * len(unite)
    taille = max(32, min(140, int(dessin.zone * 0.95 * 72 / max(largeur_em, 1.0))))
    _, cadre = dessin.zone_texte(diapositive, dessin.marge, haut, dessin.zone, libre)
    cadre.vertical_anchor = MSO_ANCHOR.MIDDLE
    paragraphe = cadre.paragraphs[0]
    paragraphe.alignment = PP_ALIGN.CENTER
    for texte, corps in ((nombre, taille), (unite, max(20, round(taille * 0.4)))):
        if texte:
            execution = paragraphe.add_run()
            execution.text = texte
            dessin.style(execution, corps, couleur, gras, dessin.theme["police_titre"])
    if libelle:
        ligne = cadre.add_paragraph()
        ligne.alignment = PP_ALIGN.CENTER
        execution = ligne.add_run()
        execution.text = libelle
        dessin.style(execution, 28 if len(libelle) <= 90 else 22, dessin.theme["texte"])
    if notes:
        diapositive.notes_slide.notes_text_frame.text = notes
    return diapositive
