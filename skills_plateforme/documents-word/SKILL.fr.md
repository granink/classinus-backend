> [English version](./SKILL.md) · **Version française**

---
name: "Documents Word"
description: "Méthode officielle Classinus pour créer ou modifier un document Word (.docx) propre : titres, listes, tableaux, pagination, mise en page A4. À lire avant de produire un fichier .docx."
---

# Documents Word (.docx)

À utiliser quand l'utilisateur veut un fichier Word, à créer ou à modifier. Pour un texte à lire dans la réponse, ne fabrique pas de fichier.

## 1. La règle : c'est toi qui conçois le document

Classinus n'impose aucune mise en page, aucune structure, aucune police, aucune couleur. Tu les décides d'après le sujet, le lecteur et l'usage du document, avec ton propre jugement de designer. Il n'y a pas de modèle maison à reproduire : deux documents, comme deux modèles d'IA, doivent pouvoir donner des résultats nettement différents. Classinus te donne seulement les bonnes pratiques, des exemples et ce qu'il faut éviter.

Construis le fichier toi-même dans le bac à sable (`gerer_execution_code`), avec `python-docx` ou la bibliothèque `docx` de Node, en descendant au XML de Word quand c'est nécessaire. Avant d'écrire le code, décide en quelques lignes qui va lire, pour quoi faire, et quelle direction visuelle tu prends. Ne garde pas l'apparence par défaut de la bibliothèque, et ne ressors pas par réflexe la mise en page que tu ferais pour n'importe quel sujet.

`generer_document_word` reste disponible dans trois cas : le bac à sable ne fonctionne pas, la personne demande ce gabarit rapide, ou un document commencé avec cet outil doit être continué. Au delà de 15 pages environ ou pour un nombre de pages exact, utilise `generer_document_long`.

## 2. Bonnes pratiques

**La première page décide de tout.** Elle doit avoir l'air d'un travail professionnel, même vue seule.
- Une hiérarchie évidente : on comprend en une seconde ce qu'est le document, puis de qui il vient et de quand il date.
- Une composition voulue qui se sert de toute la page : alignements nets, blocs groupés, vide placé avec intention. Un titre et trois lignes qui flottent au milieu du blanc n'est pas une composition.
- Une intention visible, quelle qu'elle soit : sobre ou audacieuse, dense ou aérée. Elle se tient d'un bout à l'autre.
- Tous les documents n'ont pas besoin d'une page de garde. Une lettre, un CV, un examen ou une note commencent directement par leur contenu, avec un en tête soigné.

**Dans tout le document.**
- Vrais styles de titres, vraies listes, vrais tableaux, pour que le sommaire et la navigation fonctionnent.
- Des choix cohérents entre eux (tailles, polices présentes dans Word, couleurs, espacements réglés sur les styles) et un texte toujours lisible.
- Tableaux aux largeurs fixées, avec marges dans les cellules, ligne d'en tête répétée et nombres alignés à droite.
- A4 sauf demande ou usage contraire, numéros de page, un titre jamais seul en bas de page.

**Exemples de jugement.** Ils portent sur la qualité, jamais sur une mise en page à reprendre.
- Faible : le titre centré au tiers de la page, l'auteur et la date centrés dessous, le reste vide. Fort : chaque élément a une place qui s'explique par le sujet et le lecteur.
- Faible : la même page de garde pour un rapport de chimie, un dossier de mode et un contrat. Fort : on devine le domaine avant d'avoir lu.
- Faible : des ornements ajoutés pour faire joli. Fort : chaque forme ou couleur aide à lire ou à situer.

Avant de coder, imagine au moins trois directions vraiment différentes, écarte la première qui t'est venue si tu la ferais pour n'importe quel sujet, et garde celle qui sert le mieux ce document.

## 3. À éviter absolument

**Les signes d'un texte écrit par une IA.** Tirets longs et doubles tirets, emojis décoratifs, formules creuses (« Dans un monde en constante évolution », « Il est important de noter », « En conclusion, force est de constater »), énumérations toujours par trois, gras semé partout, listes à puces là où une phrase suffit, titres tous bâtis sur le même moule, introduction qui annonce sans rien dire, conclusion qui répète.

**Le faux.** Aucun nom, chiffre, date, citation ou référence inventé. Ce qui manque se demande, ou se marque clairement « [à compléter] ».

**Les défauts de mise en page.** Titres bleus par défaut de la bibliothèque, paragraphes vides pour espacer, puces tapées à la main, signes Markdown restés visibles, texte courant centré, arc en ciel de couleurs, tableau qui déborde, page presque vide par accident, titre séparé de son texte.

## 4. Regarder avant de livrer

Enregistre le .docx dans le workspace, puis appelle `gerer_execution_code` avec `action: "voir_image"` et `path` vers ce fichier : la première page, puis une page du milieu. Juge la première page sévèrement : la donnerais tu telle quelle à un client ? Sinon corrige et regarde de nouveau. Si le rendu reste impossible, dis que la mise en page n'a pas été vérifiée.

Techniquement : `python-docx` crée par défaut une page au format Letter (règle A4 avec `Mm(210)` et `Mm(297)`), le numéro de page est un champ PAGE (`w:fldSimple`), une commande dure 3 minutes au plus et un long contenu s'écrit dans plusieurs fichiers. Si la bibliothèque manque, installe la avec pip, après `demander_acces_reseau` pour pypi.org si le réseau est fermé.

## 5. Livrer

`download_files` avec `path` vers le seul fichier .docx : il reçoit son lien. Termine par une phrase sur ce que contient le document et ce que la personne doit vérifier.

## 6. Modifier un document existant

Choisis la méthode la plus simple qui convient :

- Pour un changement simple (remplacer un texte, ajouter ou supprimer un paragraphe, ajouter un titre ou un tableau), appelle `modifier_document_conversation` avec le lien réel `url_fichier`. Aucun bac à sable n'est nécessaire et l'original reste intact. Lis d'abord le fichier avec `lire_document_conversation` pour connaître son contenu exact.
- Pour tout ce qui demande un contrôle fin (styles, mise en page, images, en-têtes et pieds de page), suis les étapes ci-dessous.

1. Copie le fichier joint dans le bac à sable avec l'action importer_fichier (url_fichier : le lien réel indiqué après le fichier, jamais inventé).
2. Ouvre-le avec `Document(chemin)` et modifie seulement ce qui est demandé : les styles, en-têtes et pieds de page existants restent.
3. Enregistre sous un nouveau nom. L'original reste intact.

## Images

Seulement quand des images aideraient vraiment (pas pour un contrat, une lettre, un rapport simple, des chiffres). Avant d'écrire, demande à l'utilisateur en une courte phrase de ta façon s'il veut des images ; n'en ajoute aucune sans un oui. Si oui, cherche-les avec `rechercher_image` et garde seulement les résultats qui conviennent. Si rien de pertinent n'en sort, utilise un site d'images gratuites (le skill Conception d'interface en donne des exemples : cette liste n'est qu'un exemple, tu peux choisir tout autre site gratuit et légal qui convient). Vérifie d'abord que le site est joignable (action `network`) : les sites de la liste d'exemple le sont normalement déjà, utilise-les directement. Seulement pour un site non joignable, dis dans le chat lequel tu veux utiliser, puis appelle `demander_acces_reseau`. Télécharge chaque image choisie dans le workspace (moins de 1 Mo), ouvre-la avec `voir_image` et garde seulement celles qui correspondent à ce que dit la diapositive ou la section. N'utilise jamais `generer_image` pour un document sérieux : sa qualité est faible, réserve-la aux contenus légers et ludiques.

## Regarder le résultat avant de livrer

Tu ne vois pas les pixels toi-même : une image peut être coupée, trop petite ou mal placée sans que tu le saches. Après avoir généré le fichier, et dès qu'il contient des images, appelle `gerer_execution_code` avec `action: "voir_image"` et `url_fichier` égal au lien renvoyé par l'outil de génération (ou `path` pour un fichier construit dans le bac à sable). `page` choisit la page ou la diapositive (à partir de 1). La réponse est le rendu réel avec une analyse écrite qui dit, pour l'image de cette page, si elle est entière ou coupée sur un bord et quelle part de la page elle occupe. Regarde chaque page ou diapositive qui a une image (au moins la première de chaque type, et toujours celles que la personne verra d'abord). Corrige ce qui ne va pas, regénère, puis regarde de nouveau : une image coupée sur un bord demande `cadrage: "entiere"` ou une autre `position` ; une image sous environ un quart de la largeur de la page ou de la surface de la diapositive est trop petite, donc augmente `taille`, ou retire l'image si elle ne se lit pas à cette taille. Ne dis jamais que le document est prêt avant d'avoir regardé ses images. Pour un document à colonnes, à équations numérotées ou à en-tête, regarde de la même façon la première page et une page du milieu.
