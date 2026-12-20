> [English version](./SKILL.md) · **Version française**

---
name: "Documents PowerPoint"
description: "Méthode officielle Classinus pour créer ou modifier une présentation PowerPoint (.pptx) lisible : format 16:9, une idée par diapositive, graphiques natifs, notes de l'orateur. À lire avant de produire un fichier .pptx."
---

# Présentations PowerPoint (.pptx)

À utiliser quand l'utilisateur veut un fichier PowerPoint, à créer ou à modifier. Pour un plan de présentation à lire dans la réponse, ne fabrique pas de fichier.

## 1. Créer une présentation : utilise generer_document_powerpoint

C'est la façon normale de créer un diaporama. Ni bac à sable ni installation. Choisis des couleurs qui vont avec le contenu, aucune palette n'est imposée. L'outil gère le sommaire, les formules, les images par adresse publique, les tableaux, les graphiques natifs et les notes de l'orateur, et répartit sur plusieurs diapositives ce qui ne tient pas. Pour une présentation de 40 diapositives au plus environ, appelle l'outil une fois avec les 10 à 15 premières diapositives, puis de nouveau avec `url_presentation` égal à l'URL renvoyée, autant de fois que nécessaire. Pour une très longue présentation (plus de 40 diapositives environ, ou un nombre exact de diapositives) : utilise `generer_document_long` avec `format: "powerpoint"`. Tu n'écris que le plan, une liste de sections `{titre, pages, consigne}` où `pages` est le nombre de diapositives de la section (100 diapositives = par exemple 10 sections de 10), plus un `brief` et les couleurs ; le serveur rédige les diapositives section par section, compte les diapositives réelles du fichier et complète s'il en manque. Chaque appel travaille environ 3 minutes et rend l'avancement : rappelle-le tout de suite avec `reprise_id` jusqu'au lien, et n'affirme jamais que le nombre de diapositives est atteint si la réponse dit le contraire.

Varie les mises en page : une diapositive peut avoir `colonnes` (2 ou 3), `chiffres` (chiffres clés avec `valeur` et `libelle`) ou `citation`, au lieu de tout écrire en puces. Un long texte passe seul en deux colonnes avant de se répartir sur plusieurs pages, un tableau remplit la page, et une formule à fraction ou somme dans une phrase est dessinée. Les images viennent d'une adresse publique ou d'une image intégrée `data:image/png;base64,...`. Chaque image peut recevoir des réglages que tu choisis selon la demande : `position` (`gauche`, `droite`, `haut`, `bas`, `centre`, `plein`), `taille` (pourcentage de la diapositive), `cadrage` (`remplir` rogne l'image pour remplir sa zone, `entiere` la garde entière avec des marges) et `texte_dessus` (phrase posée sur l'image avec un voile ; en plein cadre le titre y passe aussi). Sans réglage, l'image se place comme d'habitude. Six décors (`bande`, `cercles`, `filet`, `angle`, `pastilles`, `double`), douze polices de titre et sept polices de texte (`police_corps`). Pour une suite d'étapes ou une boucle, utilise `schema` (`type` `processus` ou `cycle`, et `etapes`) : de vraies formes reliées par de vraies flèches, 2 à 8 étapes par diapositive, modifiables dans PowerPoint ; préfère-le au bac à sable pour les schémas de processus et de cycle. Le mouvement se dose : `transition` (`fondu`, `poussee` ou `balayage`) pour toute la présentation, la `transition` propre à une diapositive (ou `aucune`), `animation: "puces"` sur une diapositive dont l'orateur commente les puces une à une, et `animation: "etapes"` sur une diapositive de schéma pour que ses étapes apparaissent une par clic (sur toutes les parties d'un schéma coupé en plusieurs diapositives). N'en ajoute pas quand la personne n'a pas demandé de mouvement et ne présente pas en direct.

**Contrôle visuel et plusieurs versions.** Après chaque fabrication, le serveur regarde le rendu réel des pages. Une ligne « Attention : Le contrôle visuel du rendu signale ... » veut dire qu'un contenu touche le bord, qu'une page est vide ou que la dernière page ne contient presque rien. Après le lien, la réponse te demande aussi de regarder toi-même les vraies pages avec `voir_image` (texte illisible, éléments qui se chevauchent, image coupée, formule restée en code) : fais-le avant de dire que la présentation est prête, puis corrige le contenu et rappelle l'outil, une seule fois ; si le même problème revient, livre le fichier et dis-le à la personne. Quand voir plusieurs apparences aide vraiment la personne à choisir (présentation de projet, pitch, cours), passe `autres_versions` avec des styles de plus, bien différents (autres couleurs et autre police) : le serveur fabrique le même contenu avec chaque style et renvoie un lien par version, sans que tu réécrives le texte. Jamais pour une note rapide, un examen ou un document utilitaire, ni pour une présentation écrite en plusieurs appels, et seulement dans la limite de diapositives donnée par la description de l'outil (au delà, une seule version est faite). Présente les versions avec leur lien et demande laquelle la personne préfère. Pour la bonne structure d'un CV, d'un rapport de stage, d'un examen ou d'un devis, lis le skill Modèles de documents.
Quand une suite doit venir, mets `partie_intermediaire=true` : ni aperçu, ni contrôle, ni autres versions pour cette partie. Mets-le à false ou omets-le au dernier appel.

**Vrai thème et modèle de l'utilisateur.** La présentation porte un vrai thème PowerPoint et de vraies mises en page (couverture, section, contenu) : changer le thème dans PowerPoint restyle toutes les diapositives, et une diapositive ajoutée à la main s'accorde. Si l'utilisateur a joint son propre modèle (.pptx ou .potx), donne son lien réel dans `url_modele` au premier appel : la présentation est faite avec ses couleurs, ses polices et ses mises en page, et tu laisses `couleurs`, `decor` et les polices vides sauf demande contraire. Les autres versions ne se font pas avec un modèle.

N'utilise le bac à sable (section 2) que pour ce que l'outil ne sait pas faire (placement libre de formes, schéma autre qu'un processus ou un cycle).

## 2. Règles de rédaction, et le bac à sable si nécessaire

- Une idée par diapositive. Le titre dit la conclusion (8 mots au plus), pas le sujet. Environ 30 mots de corps au plus : trois à cinq puces courtes, ou un visuel.
- Une diapositive par idée et une conclusion avec la suite à donner. Pas de diapositive "Merci" vide.
- Des images seulement si l'utilisateur les fournit ou si elles servent le propos (voir Images plus bas). Des notes de l'orateur quand c'est utile.

Dans le bac à sable (`gerer_execution_code`) : vérifie `python -c "import pptx"` et, s'il manque, `pip install python-pptx` (demande l'accès réseau à `pypi.org` si besoin). Format 16:9 (`Inches(13.333)` sur `Inches(7.5)`), mise en page vide, une palette et une police, titres de 32 à 40 pt et corps de 18 à 24 pt, jamais sous 14 pt, graphiques natifs (`CategoryChartData`). Une commande dure 3 minutes au plus, run_command accepte 10000 caractères et un fichier ne dépasse pas 1 Mo, images comprises.

## 3. Modifier une présentation existante

Choisis la méthode la plus simple qui convient :

- Pour un changement simple (remplacer un texte, ajouter ou supprimer une diapositive, changer les notes de l'orateur), appelle `modifier_document_conversation` avec le lien réel `url_fichier`. Aucun bac à sable n'est nécessaire et l'original reste intact. Lis d'abord le fichier avec `lire_document_conversation` pour connaître son contenu exact.
- Pour tout ce qui demande un contrôle fin (mises en page, images, graphiques, position des formes), suis les étapes ci-dessous dans le bac à sable.

1. Copie le fichier joint dans le bac à sable avec importer_fichier (url_fichier : le lien réel indiqué après le fichier, jamais inventé).
2. Ouvre-le avec `Presentation(chemin)`, garde ses mises en page et son thème, et modifie seulement ce qui est demandé.
3. Enregistre sous un nouveau nom. L'original reste intact.

## 4. Vérifier avant de livrer (bac à sable seulement)

Regarde le rendu avec `voir_image` (voir Regarder le résultat avant de livrer), et vérifie aussi par les mesures. Rouvre le fichier et, pour chaque diapositive, contrôle que chaque forme reste dans les limites de la diapositive (`left + width <= slide_width`, `top + height <= slide_height`), compte les mots, et signale celles qui dépassent 40 mots ou dont une forme déborde. Relis le texte pour les fautes. Dis honnêtement à l'utilisateur que tu n'as pas pu contrôler le rendu à l'œil si c'est le cas.

## 5. Livrer

Avec l'outil, donne le lien renvoyé. Depuis le bac à sable, utilise l'action download_files avec path vers ce seul fichier. Si le fichier dépasse la limite de taille de téléchargement, dis-le. Termine par une phrase : le nombre de diapositives, le fil de la présentation et les choix de design.

## Images

Seulement quand des images aideraient vraiment (pas pour un contrat, une lettre, un rapport simple, des chiffres). Avant d'écrire, demande à l'utilisateur en une courte phrase de ta façon s'il veut des images ; n'en ajoute aucune sans un oui. Si oui, cherche-les avec `rechercher_image` et garde seulement les résultats qui conviennent. Si rien de pertinent n'en sort, utilise un site d'images gratuites (le skill Conception d'interface en donne des exemples : cette liste n'est qu'un exemple, tu peux choisir tout autre site gratuit et légal qui convient). Vérifie d'abord que le site est joignable (action `network`) : les sites de la liste d'exemple le sont normalement déjà, utilise-les directement. Seulement pour un site non joignable, dis dans le chat lequel tu veux utiliser, puis appelle `demander_acces_reseau`. Télécharge chaque image choisie dans le workspace (moins de 1 Mo), ouvre-la avec `voir_image` et garde seulement celles qui correspondent à ce que dit la diapositive ou la section. N'utilise jamais `generer_image` pour un document sérieux : sa qualité est faible, réserve-la aux contenus légers et ludiques.

## Regarder le résultat avant de livrer

Tu ne vois pas les pixels toi-même : une image peut être coupée, trop petite ou mal placée sans que tu le saches. Après avoir généré le fichier, et dès qu'il contient des images, appelle `gerer_execution_code` avec `action: "voir_image"` et `url_fichier` égal au lien renvoyé par l'outil de génération (ou `path` pour un fichier construit dans le bac à sable). `page` choisit la page ou la diapositive (à partir de 1). La réponse est le rendu réel avec une analyse écrite qui dit, pour l'image de cette page, si elle est entière ou coupée sur un bord et quelle part de la page elle occupe. Regarde chaque page ou diapositive qui a une image (au moins la première de chaque type, et toujours celles que la personne verra d'abord). Corrige ce qui ne va pas, regénère, puis regarde de nouveau : une image coupée sur un bord demande `cadrage: "entiere"` ou une autre `position` ; une image sous environ un quart de la largeur de la page ou de la surface de la diapositive est trop petite, donc augmente `taille`, ou retire l'image si elle ne se lit pas à cette taille. Ne dis jamais que le document est prêt avant d'avoir regardé ses images.
