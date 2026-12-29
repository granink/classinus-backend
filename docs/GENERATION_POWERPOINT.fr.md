# Schémas, transitions et animations PowerPoint

[English version](GENERATION_POWERPOINT.md) · **Version française**

L'outil `generer_document_powerpoint` produit un fichier `.pptx`. La présentation est construite dans `core/generation_pptx_riche.py` (sans stockage ni réseau), enregistrée par `core/generation_documents.py` et décrite au modèle dans `core/outils_generation_documents.py`. Cette page couvre les trois fonctions ajoutées le 20 décembre 2026 : schémas, transitions et animations. Tous les réglages sont dans `PARAMETRES`, en haut du constructeur.

## Schémas : `schema`

Une diapositive peut porter `"schema": {"type": "processus" ou "cycle", "etapes": [...]}`. Chaque étape est un texte court ou `{"titre": ..., "texte": ...}`.

- **Processus** : étapes sur une ligne, reliées par des flèches. Au-delà de 4 étapes, elles passent sur deux rangées, et la flèche de la fin de la première rangée vers le début de la seconde fait un coude sous la première rangée.
- **Cycle** : étapes placées sur un cercle, la dernière renvoie à la première. De 3 à 8 étapes. En dehors, un processus est dessiné et le modèle en est informé.
- 8 étapes au plus par diapositive. Un schéma plus long continue sur la suivante, dont le titre porte la mention (2/3), comme pour tout contenu : rien n'est perdu.
- Les étapes sont de vraies formes et leur texte reste modifiable. Dans un processus, les flèches sont des connecteurs collés aux étapes. Dans un cycle, ce sont des arcs qui suivent le cercle (modifiables, mais elles ne suivent pas une étape déplacée).
- La taille du texte diminue jusqu'à ce qu'il tienne dans son étape. S'il ne tient toujours pas, le modèle reçoit un avertissement pour raccourcir le texte.
- Un schéma inutilisable (pas un dictionnaire, moins de deux étapes, type inconnu) est signalé au modèle et n'est pas dessiné.

## Illustrations dessinées : `dessin` (27 décembre 2026)

Une diapositive peut porter `"dessin": {"elements": [...]}` : une scène faite de formes PowerPoint modifiables (soleil, nuage, goutte, montagne, etc.), d'étiquettes et de flèches courbes, placées en pourcentage de la zone sous le titre. Le code est dans `core/dessin_libre_pptx.py`. Une forme inconnue est signalée au modèle.

## Contenu reçu en liste

Si `contenu` ou `puces` arrive en liste d'objets `{"titre", "texte"}`, même écrite comme une chaîne, elle devient des puces au titre en gras. La structure brute n'est jamais affichée.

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

## Langages visuels : `langage` (21 décembre 2026)

Les couleurs et les polices étaient déjà choisies par le modèle, mais la structure des diapositives était la même partout. Un langage visuel change maintenant la structure elle-même. Le catalogue est dans `core/langages_pptx.py` (données et placement de la couverture) et il est dessiné par `core/generation_pptx_riche.py` et `core/theme_pptx.py`.

| Langage | Ce qui change |
|---|---|
| `classique` | titre à gauche et trait sous le titre, cartes à bande latérale, puces rondes (l'apparence d'origine) |
| `editorial` | couverture centrée entre deux filets, titres sans trait avec un petit carré, cartes cernées d'un contour, tirets |
| `moderne` | grand bandeau de couleur derrière chaque titre, couverture en deux panneaux, cartes arrondies, filet en pied |
| `entreprise` | barre verticale devant le titre, bande de couleur au bord gauche, couverture à large bandeau, puces carrées |
| `magazine` | titre sur un onglet collé au bord, couverture à titre en bas sous une bande, fond teinté, puces en flèche |
| `epure` | très aéré : couverture encadrée, titres sans ornement, cartes en simple contour, tirets fins |
| `vivant` | titres centrés avec un trait court, coin de couleur, fond teinté, cartes arrondies, couverture centrée |
| `solennel` | cadre fin autour de chaque page, titres centrés, couverture encadrée, puces en losange |

- **Ce qu'un langage règle :** la place du titre de la couverture et son décor, l'en-tête de chaque diapositive de contenu (trait, bandeau, barre verticale, onglet, centré), un décor derrière le texte (bande latérale, bande en pied, cadre, coin), un fond de page teinté, la forme des cartes de chiffres clés, celle des étapes d'un schéma et les symboles des puces.
- **Choix :** le modèle précise toujours `langage` pour une nouvelle présentation, sinon l'outil refuse. Rien n'est tiré du titre. Un nom inconnu compte comme aucun choix.
- **Suite et versions :** une suite (`url_presentation`) garde le langage du début. Une présentation faite avant cette fonction reste `classique`. La carte 1 est un des 8 langages, les cartes 2 et 3 sont `affiche` et `rapport`.
- **Modèle et anciennes présentations :** avec un modèle de la personne, ou une présentation faite avant le thème, le langage est ignoré (`classique`) : le modèle l'emporte.
- **La couverture et le fond sont dans les mises en page**, donc changer le thème dans PowerPoint restyle toujours chaque diapositive. Les animations et les transitions marchent avec chaque langage.
- **Mode libre :** seulement quand la personne, après une première livraison, veut plus de variété que les langages n'en donnent, le modèle construit le fichier lui-même dans le bac à sable. Jamais comme premier geste.

## Remplissage de la page (26 décembre 2026)

Les colonnes sont dessinées par `core/colonnes_pptx.py`.

- **Colonnes d'une seule phrase :** une carte par colonne, dans la forme du langage visuel, au milieu de la page, sans puce. Un texte trop long pour une carte garde la présentation ordinaire.
- **Autres colonnes :** le bloc est centré verticalement quand il tient sur une page.
- **Processus :** cases plus hautes, texte plus grand et de même taille dans toutes les étapes ; un nombre reste sur la même ligne que le mot qui le suit.

## Variété entre les pages (26 décembre 2026)

`core/variete_pptx.py` dessine une liste courte de trois façons qui alternent d'une page à la suivante : la liste habituelle, des cartes côte à côte, ou des bandes les unes sous les autres. Le texte n'est pas modifié, et les couleurs, les polices et la forme des cartes restent celles du langage visuel.

Une phrase seule sur une page s'affiche sans puce, agrandie, au milieu de la page.

- **Pages concernées :** 3 à 6 puces de 120 caractères au plus, sur une seule page, sans numéro, sous-puce, formule, code, image, tableau ni graphique.
- **Jamais :** avec le langage `classique`, avec un modèle fourni par la personne, ou quand une animation est demandée.

## Graphiques (25 décembre 2026)

Les graphiques restent de vrais graphiques PowerPoint, habillés par `core/graphiques_pptx.py`.

- **Colonnes et barres :** les valeurs sont écrites, sans échelle ni quadrillage. Au-delà de 12 valeurs, l'échelle pâle remplace les valeurs.
- **Courbes :** échelle pâle et dernière valeur de chaque ligne. Deux fins proches sont écrites l'une au-dessus, l'autre au-dessous.
- **Série unique :** son nom (souvent l'unité) est écrit au-dessus du graphique, sans titre dans le graphique.
- **Ordre et nombres :** les barres horizontales suivent l'ordre donné ; les milliers sont séparés et les décimales conservées (deux au plus).

## Ce qui n'est pas fait

- Pas d'autre animation par forme, pas d'effet de sortie, pas de minutage automatique : une présentation qui défile seule est une autre fonction.
- Les autres schémas que le processus et le cycle (arbres, matrices) ne sont pas construits.

## Tests

`tests/test_generation_pptx_riche.py` vérifie les formes et les flèches collées, les deux rangées, le cycle fermé sans chevauchement, la continuation, les avertissements, l'ordre des éléments XML exigé par PowerPoint pour les transitions et les animations, et qu'une suite garde la transition.

## Dessins SVG

Une diapositive peut porter la clé `svg` : un document SVG complet écrit par le modèle choisi. `core/dessin_svg_pptx.py` retire les scripts et les ressources extérieures, rend une copie PNG avec Chromium (sans réseau) et place l'image vectorielle avec ce secours. PowerPoint récent affiche le SVG et peut le convertir en formes ; les autres lecteurs affichent le PNG. Un texte qui sort du dessin ou qui en chevauche un autre est signalé au modèle pour qu'il le redessine. La clé `dessin` (formes modifiables) reste disponible.

## Deux images sur une diapositive

Avec deux images (ou une image et un dessin), `core/deux_images_pptx.py` les pose côte à côte sur la même diapositive, sans chevauchement. Les positions `haut` et `bas` sans texte les empilent. Un texte court reste au dessus ; un texte long garde ses pages, avant celle des images. Le modèle reste libre de donner sa propre diapositive à chacune. Trois images ou plus gardent la répartition sur plusieurs pages.

## Couverture dessinée et motif (28 décembre 2026)

Le modèle choisi peut dessiner la couverture avec l'argument `couverture_dessin` : un SVG plein cadre, un petit SVG `motif`, et la place du `titre`, du `sous_titre` et d'un `mot` géant facultatif. Ces trois textes restent des textes PowerPoint modifiables. `core/couverture_dessinee.py` pose le tout.

- **Couleurs par rôle :** les SVG écrivent `{principale}`, `{accent}`, `{fond}`, `{texte}`, `{couverture}` et `{texte_couverture}`. Les autres versions recolorent donc le dessin.
- **Accord entre les pages :** le motif revient en haut à droite des pages de contenu (la largeur du titre est réduite d'autant) et en grand sur les pages de section.
- **Suite d'une présentation :** le motif déjà posé est repris.
- **Limites :** pas sur le modèle `.pptx` de la personne. Les polices restent celles de la liste. La qualité du dessin dépend du modèle. Si le dessin manque ou est illisible, le serveur le demande au modèle choisi (`core/couverture_secours.py`) ; en dernier recours la couverture habituelle est gardée. L'appel n'est jamais refusé pour cela.
- Le rendu PNG de secours utilise `core/dessin_svg_pptx.py` (Chromium, sans réseau).
