> [English version](./SKILL.md) · **Version française**

---
name: "Documents PowerPoint"
description: "Méthode officielle Classinus pour créer ou modifier une présentation PowerPoint (.pptx) lisible : format 16:9, une idée par diapositive, graphiques natifs, notes de l'orateur. À lire avant de produire un fichier .pptx."
---

# Présentations PowerPoint (.pptx)

À utiliser quand l'utilisateur veut un fichier PowerPoint, à créer ou à modifier. Pour un plan de présentation à lire dans la réponse, ne fabrique pas de fichier.

## 1. La règle : c'est toi qui conçois la présentation

Classinus n'impose aucune mise en page, aucune structure, aucune police, aucune couleur, aucun décor. Tu les décides d'après le sujet, la salle et l'usage de la présentation, avec ton propre jugement de designer. Il n'y a pas de modèle maison à reproduire : deux présentations, comme deux modèles d'IA, doivent pouvoir donner des résultats nettement différents. Classinus te donne seulement les bonnes pratiques et ce qu'il faut éviter.

Construis le fichier toi-même dans le bac à sable (`gerer_execution_code`), avec `python-pptx` ou la bibliothèque `pptxgenjs` de Node, en descendant au XML de PowerPoint quand c'est nécessaire. Avant d'écrire le code, décide en quelques lignes qui va regarder, ce que la salle doit retenir, et quelle direction visuelle tu prends. Ne garde pas l'apparence par défaut de la bibliothèque, et ne ressors pas par réflexe la mise en page que tu ferais pour n'importe quel sujet.

`generer_document_powerpoint` reste disponible dans trois cas : le bac à sable ne fonctionne pas, la personne demande ce gabarit rapide, ou une présentation commencée avec cet outil doit être continuée. Pour plus de 40 diapositives environ ou un nombre exact de diapositives, utilise `generer_document_long` avec `format: "powerpoint"`.

## 2. Bonnes pratiques

**La couverture décide de tout.** Vue seule, elle dit le sujet et annonce une intention.

**Sur chaque diapositive.**
- Une seule idée. Le titre dit la conclusion, pas la rubrique.
- Peu de texte : la diapositive accompagne l'orateur, elle ne le remplace pas. Le détail va dans les notes.
- La forme suit le contenu : une comparaison, une suite, une proportion, une hiérarchie ou un chiffre ne se montrent pas de la même façon. Une liste de puces est le dernier recours.
- La composition se sert de toute la diapositive, avec des alignements nets et un vide placé avec intention.

**D'un bout à l'autre.**
- Une direction tenue (tailles, polices présentes dans PowerPoint, couleurs, marges), avec des compositions qui changent selon ce que chaque diapositive dit.
- 16:9, texte lisible du fond de la salle, contraste franc.
- Graphiques natifs, tableaux natifs et vraies formes, pour que la personne puisse les modifier.

**Exemples de jugement.** Ils portent sur la qualité, jamais sur une mise en page à reprendre.
- Faible : « Résultats » suivi de six puces. Fort : le titre donne le résultat et un visuel le prouve.
- Faible : la même présentation pour un cours de biologie, un pitch et un bilan financier. Fort : on devine le domaine avant d'avoir lu.
- Faible : la même composition répétée dix fois. Fort : le rythme suit le récit.

**Sors de tes réflexes.** Sans effort, un modèle redonne toujours la même présentation. Avant de coder, écris les choix qui te sont venus en premier : fond de la couverture, fond des pages, famille de police des titres, couleurs, place du titre, manière de montrer les chiffres. Ce sont tes réflexes : change les, sauf ceux que le sujet ou la demande justifient précisément. Puis choisis une direction tirée de ce sujet, de ce lieu et de ce public (leurs objets, leurs matières, leurs documents), qui n'irait pas telle quelle à un autre sujet.

## 3. À éviter absolument

**Les signes d'une IA.** Tirets longs et doubles tirets, emojis décoratifs, formules creuses, énumérations toujours par trois, gras semé partout, titres tous bâtis sur le même moule, trait de couleur sous chaque titre, rangées de cartes identiques par réflexe, icônes posées sans raison, diapositive « Merci » vide.

**Le faux.** Aucun nom, chiffre, date, citation ou référence inventé. Ce qui manque se demande, ou se marque clairement « [à compléter] ».

**Les défauts de mise en page.** Thème par défaut de la bibliothèque, texte qui déborde ou sort de la diapositive, formes qui se chevauchent sans le vouloir, corps sous 14 pt, puces tapées à la main, signes Markdown restés visibles, arc en ciel de couleurs, image déformée.

## 4. Mouvement, notes et formules

- Du mouvement seulement si la personne le demande ou présente en direct. Pour un schéma expliqué à l'oral, chaque étape peut apparaître au clic avec sa flèche (élément XML `p:timing` de la diapositive, à écrire toi-même). Vérifie que le fichier s'ouvre toujours après l'ajout.
- Notes de l'orateur : `slide.notes_slide.notes_text_frame.text`.
- Les formules ne restent jamais en code LaTeX : dessine les en image (par exemple avec matplotlib) ou écris de vraies équations PowerPoint.
- Modèle fourni par la personne (.pptx ou .potx) : importe le dans le bac à sable, garde son thème et ses mises en page.

## 5. Regarder avant de livrer

Enregistre le .pptx dans le workspace, puis appelle `gerer_execution_code` avec `action: "voir_image"`, `path` vers ce fichier et `page` pour choisir la diapositive : la couverture, puis les diapositives les plus chargées et toutes celles qui ont une image (entière, sans coupure au bord, assez grande pour être lue). Juge sévèrement : la projetterais tu telle quelle ? Vérifie aussi par le code que chaque forme reste dans la diapositive. Corrige et regarde de nouveau. Si le rendu reste impossible, dis que la mise en page n'a pas été vérifiée.

Techniquement : règle `slide_width = Inches(13.333)` et `slide_height = Inches(7.5)`, une commande dure 3 minutes au plus, run_command accepte 10000 caractères, un long contenu s'écrit dans plusieurs fichiers. Si la bibliothèque manque, installe la avec pip, après `demander_acces_reseau` pour pypi.org si le réseau est fermé.

## 6. Livrer

`download_files` avec `path` vers le seul fichier .pptx : il reçoit son lien. Termine par une phrase sur le fil de la présentation et ce que la personne doit vérifier.

## 7. Modifier une présentation existante

Choisis la méthode la plus simple qui convient :

- Pour un changement simple (remplacer un texte, ajouter ou supprimer une diapositive, changer les notes de l'orateur), appelle `modifier_document_conversation` avec le lien réel `url_fichier`. Aucun bac à sable n'est nécessaire et l'original reste intact. Lis d'abord le fichier avec `lire_document_conversation` pour connaître son contenu exact.
- Pour tout ce qui demande un contrôle fin (mises en page, images, graphiques, position des formes), suis les étapes ci-dessous dans le bac à sable.

1. Copie le fichier joint dans le bac à sable avec importer_fichier (url_fichier : le lien réel indiqué après le fichier, jamais inventé).
2. Ouvre-le avec `Presentation(chemin)`, garde ses mises en page et son thème, et modifie seulement ce qui est demandé.
3. Enregistre sous un nouveau nom. L'original reste intact.

## Images

Seulement quand des images aideraient vraiment (pas pour un contrat, une lettre, un rapport simple, des chiffres). Avant d'écrire, demande à l'utilisateur en une courte phrase de ta façon s'il veut des images ; n'en ajoute aucune sans un oui. Si oui, cherche-les avec `rechercher_image` et garde seulement les résultats qui conviennent. Si rien de pertinent n'en sort, utilise un site d'images gratuites (le skill Conception d'interface en donne des exemples : cette liste n'est qu'un exemple, tu peux choisir tout autre site gratuit et légal qui convient). Vérifie d'abord que le site est joignable (action `network`) : les sites de la liste d'exemple le sont normalement déjà, utilise-les directement. Seulement pour un site non joignable, dis dans le chat lequel tu veux utiliser, puis appelle `demander_acces_reseau`. Télécharge chaque image choisie dans le workspace (moins de 1 Mo), ouvre-la avec `voir_image` et garde seulement celles qui correspondent à ce que dit la diapositive ou la section. N'utilise jamais `generer_image` pour un document sérieux : sa qualité est faible, réserve-la aux contenus légers et ludiques.

