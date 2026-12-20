# Schémas, transitions et animations PowerPoint

[English version](GENERATION_POWERPOINT.md) · **Version française**

L'outil `generer_document_powerpoint` produit un fichier `.pptx`. La présentation est construite dans `core/generation_pptx_riche.py` (sans stockage ni réseau), enregistrée par `core/generation_documents.py` et décrite au modèle dans `core/outils_generation_documents.py`. Cette page couvre les trois fonctions ajoutées le 20 décembre 2026 : schémas, transitions et animations. Tous les réglages sont dans `PARAMETRES`, en haut du constructeur.

## Schémas : `schema`

Une diapositive peut porter `"schema": {"type": "processus" ou "cycle", "etapes": [...]}`. Chaque étape est un texte court ou `{"titre": ..., "texte": ...}`.

- **Processus** : étapes sur une ligne, reliées par des flèches. Au-delà de 4 étapes, elles passent sur deux rangées, et la flèche de la fin de la première rangée vers le début de la seconde fait un coude sous la première rangée.
- **Cycle** : étapes placées sur un cercle, la dernière renvoie à la première. De 3 à 8 étapes. En dehors, un processus est dessiné et le modèle en est informé.
- 8 étapes au plus par diapositive. Un schéma plus long continue sur la suivante, dont le titre porte la mention (2/3), comme pour tout contenu : rien n'est perdu.
- Les étapes sont de vrais rectangles arrondis et les flèches de vrais connecteurs collés aux étapes. Dans PowerPoint, déplacer une étape déplace ses flèches, et le texte reste modifiable.
- La taille du texte diminue jusqu'à ce qu'il tienne dans son étape. S'il ne tient toujours pas, le modèle reçoit un avertissement pour raccourcir le texte.
- Un schéma inutilisable (pas un dictionnaire, moins de deux étapes, type inconnu) est signalé au modèle et n'est pas dessiné.

## Transitions : `transition`

- Pour toute la présentation : l'argument `transition` de l'outil donne le même effet d'entrée à chaque diapositive. Valeurs : `fondu`, `poussee`, `balayage`. Les accents et la casse sont ignorés.
- Pour une diapositive : la clé `"transition"` de la diapositive la remplace, et `"aucune"` la retire pour cette diapositive.
- La suite d'une présentation (`url_presentation`) garde la transition choisie au début ; elle est conservée dans le fichier avec les autres réglages d'apparence.
- Un nom inconnu est signalé au modèle et ignoré.

## Animations : `animation`

- Une diapositive de puces peut porter `"animation": "puces"` : les puces apparaissent en fondu, une par clic, chaque puce avec ses sous-puces.
- Il faut au moins deux puces. Sinon rien n'est ajouté et le modèle en est informé.
- Une diapositive de schéma peut porter `"animation": "etapes"` : les étapes apparaissent une par clic, chacune avec la flèche qui y mène. Dans un cycle, la flèche qui referme la boucle arrive avec la dernière étape. Un schéma coupé sur plusieurs diapositives (2/3, 3/3) s'anime de la même façon sur chaque partie.
- Il faut un schéma d'au moins deux étapes. Sinon rien n'est ajouté et le modèle en est informé.
- Seules les puces et les étapes d'un schéma sont animées, jamais les titres, images, tableaux ou graphiques.

## Ce qui n'est pas fait

- Pas d'autre animation par forme, pas d'effet de sortie, pas de minutage automatique : une présentation qui défile seule est une autre fonction.
- Les autres schémas que le processus et le cycle (arbres, matrices) ne sont pas construits.

## Tests

`tests/test_generation_pptx_riche.py` vérifie les formes et les flèches collées, les deux rangées, le cycle fermé sans chevauchement, la continuation, les avertissements, l'ordre des éléments XML exigé par PowerPoint pour les transitions et les animations, et qu'une suite garde la transition.
