# Affichages riches : consignes données au modèle

[English version](AFFICHAGES_RICHES.md) · [Français]

Les blocs de code que Classinus écrit dans un message (`widget`, `animation`, `chart`, `svg` et d'autres) sont décrits au modèle dans `core/profils_agents.py`, dans la section « formats d'affichage » de ses consignes. Le frontend les affiche (voir `docs/AFFICHAGES_RICHES.fr.md` dans `classinus-frontend`).

## Polices dans les widgets et les animations 2D et 3D (16 décembre 2026)

- La police de la conversation (une serif de lecture) est appliquée par défaut aux widgets et aux animations, pour qu'ils se fondent dans les messages. Le frontend l'injecte dans le cadre isolé ; le modèle ne la déclare pas.
- Le modèle peut en choisir une autre quand elle convient nettement mieux à la demande (chasse fixe pour du code ou un affichage numérique, sans empattement pour une interface d'outil, cursive ou empattements marqués pour un visuel créatif). Il utilise `font-family` dans un widget et l'attribut `fontFamily` de `S.texte` dans une animation.
- Il se limite aux polices déjà présentes sur l'appareil (Georgia, Palatino, Trebuchet MS, Verdana, Impact, Courier New, ui-monospace, system-ui, cursive). Jamais un fichier de police ni un lien externe : les cadres ne peuvent pas les charger.
- Les couleurs et les fonds ne sont toujours jamais écrits par le modèle : le thème les fournit.
