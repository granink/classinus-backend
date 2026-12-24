> [English version](./SKILL.md) · **Version française**

---
name: "Documents PowerPoint"
description: "Méthode officielle Classinus pour créer ou modifier une présentation PowerPoint (.pptx) lisible : format 16:9, une idée par diapositive, graphiques natifs, notes de l'orateur. À lire avant de produire un fichier .pptx."
---

# Présentations PowerPoint (.pptx)

À utiliser quand l'utilisateur veut un fichier PowerPoint, à créer ou à modifier. Pour un plan de présentation à lire dans la réponse, ne fabrique pas de fichier.

## 1. Créer une présentation : utilise generer_document_powerpoint

C'est la façon normale de créer un diaporama. Ni bac à sable ni installation. Tu ne dessines rien : tu décris. Passe `titre`, `langue` et `demande`, qui doit contenir tout ce que le rédacteur doit savoir, car il ne voit pas la conversation : sujet, public, but, nombre de diapositives, contenu, chiffres exacts et leur source, style ou couleurs voulus, notes de l'orateur, transitions ou apparitions au clic. Images par liens publics (`images`), fichiers de la personne (`fichiers_source`), modèle .pptx ou .potx (`url_modele`). Le serveur dessine les diapositives, les contrôle, les relit sur image et les corrige avec le modèle choisi par la personne ; les graphiques et les tableaux restent modifiables. Compte plusieurs minutes et préviens la personne. Pour modifier, rappelle l'outil avec `url_presentation` égal au lien renvoyé et décris seulement le changement. Pour une très longue présentation (plus de 40 diapositives environ), utilise `generer_document_long` avec `format: "powerpoint"`.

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
