# Styles des versions PowerPoint

La première version d'une présentation prend l'un des 8 langages de `core/langages_pptx.py`. Les autres versions
ont une mise en page imposée par le serveur (`core/styles_imposes_pptx.py`) : `affiche`, puis `rapport`. Le modèle
choisit toujours les couleurs et les polices.

Un style imposé est un module `core/style_<nom>_pptx.py` avec une classe `Style`. Tant que le module manque, sa
version n'est pas fabriquée. Le même principe des trois cartes vaut pour Word et PDF (`core/cartes_styles.py`).

`affiche` : titre blanc dans un bloc de couleur à gauche, pleine page de couleur pour les paragraphes et les sections, tableau en bandes, barre la plus haute en accent, très grand titre de couverture, listes numérotées, un chiffre dominant (le premier pourcentage, sinon le premier), frise à pastilles.

`rapport` : titre dans une colonne à gauche, texte sur deux colonnes avec lettrine, chiffre clé à côté des barres, empattements, filets fins, grands numéros ; un pourcentage parmi les chiffres devient un anneau.
