"""Diapositive à 2 ou 3 colonnes.

Une seule phrase par colonne : une carte par colonne, sans puce, au milieu de la page.
Sinon les colonnes ordinaires, centrées en hauteur quand elles tiennent sur une page.
"""
from core import chiffres_pptx


def dessiner(dessin, titre: str, colonnes: list, notes: str, parametres: dict, paginer, hauteur_element,
             extra_espace, lignes_necessaires):
    """colonnes : [{"titre", "flux"}], intertitre facultatif. Renvoie la première diapositive."""
    n = len(colonnes)
    ecart = parametres["ecart_colonnes_po"]
    largeur_col = (dessin.zone - ecart * (n - 1)) / n
    avec_tete = any(c["titre"] for c in colonnes)
    tete = parametres["hauteur_entete_colonne_po"] if avec_tete else 0.0
    hauteur = dessin.hauteur_libre(dessin.geometrie_titre(f"{titre} (10/10)".strip())[2]) - tete
    # Une seule phrase par colonne : une carte par colonne, sans puce, au milieu de la page.
    cartes = all(len(c["flux"]) == 1 and c["flux"][0]["genre"] == "paragraphe" and not c["flux"][0]["code"]
                 for c in colonnes)
    marge = 0.0
    if cartes:
        marge = parametres["carte_colonne_marge_po"]
        sans_puce = [{**c, "flux": [{**c["flux"][0], "puce": None}]} for c in colonnes]
        taille = min(parametres["carte_colonne_taille_max_pt"],
                     *(paginer(c["flux"], largeur_col - 2 * marge, hauteur - marge)[0] for c in sans_puce))
        # Un texte trop long pour une carte garde la présentation ordinaire, sans rien perdre.
        cartes = all(hauteur_element(c["flux"][0], taille, largeur_col - 2 * marge) <= hauteur - marge
                     for c in sans_puce)
        if cartes:
            colonnes = sans_puce
        else:
            marge = 0.0
    if not cartes:
        taille = min(paginer(c["flux"], largeur_col, hauteur)[0] for c in colonnes)
    interieur = largeur_col - 2 * marge
    pages = [paginer(c["flux"], interieur, hauteur, taille)[1] for c in colonnes]
    taille_tete = parametres["taille_entete_colonne_pt"]
    if cartes:
        tailles = parametres["carte_colonne_entete_pt"]
        taille_tete = next((s for s in tailles if all(
            lignes_necessaires(c["titre"], s, interieur, 0.55) <= 1 for c in colonnes if c["titre"])), tailles[-1])
    total = max([len(p) for p in pages] + [1])
    extra = min((extra_espace(c["flux"], taille, interieur, hauteur) for c in colonnes), default=0.0)
    premiere = None
    for rang in range(total):
        suffixe = f" ({rang + 1}/{total})" if total > 1 else ""
        diapositive, haut = dessin.entete(f"{titre}{suffixe}".strip())
        premiere = premiere or diapositive
        if total == 1:
            libre = dessin.hauteur_libre(haut)
            bloc = tete + max((sum(hauteur_element(e, taille, interieur) for e in c["flux"])
                               + extra / 72 * len(c["flux"]) for c in colonnes), default=0.0)
            if cartes:
                carte = min(libre, max(parametres["carte_colonne_hauteur_po"], bloc + 2 * marge))
                haut += max(0.0, libre - carte) / 2
                for i in range(n):
                    chiffres_pptx.carte(dessin, diapositive, dessin.marge + i * (largeur_col + ecart), haut, largeur_col, carte)
                haut += max(0.0, carte - bloc) / 2
            else:
                haut += max(0.0, libre - bloc) * 0.45
        for i, colonne in enumerate(colonnes):
            gauche = dessin.marge + i * (largeur_col + ecart) + marge
            if colonne["titre"]:
                dessin.ligne(diapositive, colonne["titre"], gauche, haut, interieur, tete,
                           taille_tete, dessin.theme["accent"], True, dessin.theme["police_titre"])
            if rang < len(pages[i]):
                dessin.flux(diapositive, pages[i][rang], gauche, haut + tete, interieur, taille,
                          extra if total == 1 else 0.0)
        if notes and rang == 0:
            diapositive.notes_slide.notes_text_frame.text = notes
    return premiere


def long_texte(dessin, flux: list, taille: int, pages: list, hauteur: float, parametres: dict, partager):
    """Un long texte tient souvent en deux colonnes, en plus gros, au lieu de plusieurs pages."""
    if not flux or (len(pages) <= 1 and taille >= parametres["taille_min_une_colonne_pt"]):
        return None
    largeur_col = (dessin.zone - parametres["ecart_colonnes_po"]) / 2
    for essai in parametres["tailles_corps_pt"]:
        if essai < parametres["taille_min_deux_colonnes_pt"]:
            break
        coupe = partager(flux, essai, largeur_col, hauteur)
        if coupe and (len(pages) > 1 or essai > taille):
            return essai, coupe
    return None
