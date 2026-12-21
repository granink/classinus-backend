# Affichages riches : consignes données au modèle

[English version](AFFICHAGES_RICHES.md) · [Français]

Les blocs de code que Classinus écrit dans un message (`widget`, `animation`, `chart`, `svg` et d'autres) sont décrits au modèle dans `core/profils_agents.py`, dans la section « formats d'affichage » de ses consignes. Le frontend les affiche (voir `docs/AFFICHAGES_RICHES.fr.md` dans `classinus-frontend`).

## Polices dans les widgets et les animations 2D et 3D (16 décembre 2026)

- La police de la conversation (une serif de lecture) est appliquée par défaut aux widgets et aux animations, pour qu'ils se fondent dans les messages. Le frontend l'injecte dans le cadre isolé ; le modèle ne la déclare pas.
- Le modèle peut en choisir une autre quand elle convient nettement mieux à la demande (chasse fixe pour du code ou un affichage numérique, sans empattement pour une interface d'outil, cursive ou empattements marqués pour un visuel créatif). Il utilise `font-family` dans un widget et l'attribut `fontFamily` de `S.texte` dans une animation.
- Il se limite aux polices déjà présentes sur l'appareil (Georgia, Palatino, Trebuchet MS, Verdana, Impact, Courier New, ui-monospace, system-ui, cursive). Jamais un fichier de police ni un lien externe : les cadres ne peuvent pas les charger.
- Les couleurs et les fonds ne sont toujours jamais écrits par le modèle : le thème les fournit.

## À quoi ressemble un fichier, une image ou un son dans le chat (21 décembre 2026)

Les consignes permanentes ne décrivent pas comment les fichiers, images et sons apparaissent dans le chat. Classinus l'apprend au moment où il en a besoin : quand un outil vient de renvoyer un fichier, `core/consignes_affichage.py` ajoute un court texte au résultat de cet outil (branché dans `core/execution_outils.py`, à côté de la détection des fichiers).

- Trois familles, reconnues à l'extension du fichier : documents (carte, lecteur à droite, cartes empilées, ouverture automatique du premier fichier), images (vignette, mosaïque quand elles sont écrites à la suite sans ligne vide, rangée quand elles sont mêlées à une vidéo de plateforme) et sons ou vidéos (lecteur intégré).
- Chaque famille n'est dite qu'une fois par échange : le texte commence par un repère, et il n'est pas redonné tant qu'un message précédent le contient.
- Rien n'est ajouté au prompt système. Si le frontend change l'apparence (`composantsMarkdownRiches.tsx`, `FichierChip.tsx`, `useOuvertureAutoReponse.ts`), les textes de `core/consignes_affichage.py` doivent suivre.
- Test : `tests/test_consignes_affichage.py`.
- Lien d'un site publié : le même module contient `TEXTE_SITE_PUBLIE`, ajouté au résultat de `publier_page` (`core/publication_page_workspace.py`, fonction `publier`). Il dit que le lien s'écrit `[nom du site](adresse)`, s'affiche avec un petit globe, s'ouvre dans le lecteur à côté de la conversation quand il existe (sinon dans un nouvel onglet) et ne s'ouvre jamais tout seul. Il suit `components/chat/LienSitePublie.tsx`.

## Ce que Classinus sait du reste de son environnement (21 décembre 2026)

Classinus doit savoir ce que l'application affiche toute seule, pour ne pas le refaire en texte. Chaque cas est dit à l'unique endroit qui convient, jamais en faisant grossir les consignes permanentes :

- **Déjà dit par le résultat de l'outil :** une capture d'écran du navigateur (`core/captures_modele.py`, « affichée à la personne »), un widget MCP (`NOTE_POUR_LE_MODELE` dans `core/ressources_ui.py`), les appels d'outils (`<appels_outils>`), les sources (`<citations_sources>`), les images et vidéos cherchées (`images_trouvees`, `videos_trouvees`).
- **Carte de confirmation d'une action sensible :** `TEXTE_CONFIRMATION` dans `core/consignes_affichage.py`, ajouté au résultat d'une action que la personne vient de valider (`core/main.py`, reprise après confirmation), une fois par échange. Il dit que l'application montre elle même la carte, donc inutile de redemander dans le texte. Un refus dit maintenant qu'il vient de la carte de confirmation.
- **Réflexion, tableaux et code :** ils n'ont aucun moment où attacher une note (ils peuvent apparaître dans n'importe quelle réponse), donc une seule courte section `<environnement_chat>` (environ 230 caractères) se trouve dans les consignes d'affichage de `core/profils_agents.py`. Elle dit que la réflexion s'affiche repliée dans la ligne des outils (à ne pas recopier dans la réponse), qu'un tableau se trie d'un clic sur une colonne, qu'un bloc de code se copie et qu'un bloc Python s'exécute avec un bouton. Elle suit `LigneReflexion.tsx`, `TableauMessage.tsx` et `BlocCode.tsx` du frontend.
- **Plafond de taille :** `tests/test_environnement_chat.py` échoue si les consignes d'affichage dépassent leur plafond, pour qu'une nouvelle règle aille d'abord là où elle sert.
