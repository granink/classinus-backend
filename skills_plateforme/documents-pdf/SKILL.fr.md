> [English version](./SKILL.md) · **Version française**

---
name: "Documents PDF"
description: "Méthode officielle Classinus pour créer un PDF ou modifier un PDF existant : fusionner, découper, pivoter, filigrane, remplir un formulaire, protéger, extraire des tableaux. À lire avant de produire ou modifier un PDF. Pour seulement lire un PDF, utiliser Lecture de PDF."
---

# Fichiers PDF

À utiliser quand l'utilisateur veut un PDF créé, ou un PDF existant modifié. S'il veut seulement lire ou comprendre un PDF, utilise le skill Lecture de PDF. S'il a seulement besoin d'un texte à lire dans la réponse, ne fabrique pas de fichier.

## 1. Deux outils qui travaillent ensemble

**Règle.** Un document neuf part TOUJOURS de `generer_document` (ou `generer_document_long`), avec ses versions de style. L'exécuteur de code vient seulement en renfort, pour un dessin ou une page précise que le générateur ne sait vraiment pas faire (schéma électrique, plan, figure sur mesure, mise en page au millimètre). Ne fabrique jamais tout le document par code, et n'utilise pas le code si le générateur sait le faire.

**Faire entrer un dessin ou une page dans le document.** Dessine-le dans le workspace en PNG haute résolution, dans le même style que le document (noir et blanc par défaut). Regarde-le avec `voir_image`, sors-le avec `download_files` et `path`, puis mets son lien dans le contenu du générateur avec `![légende](lien)` (avec `\newpage` avant et après pour une page entière). Sur un document déjà créé, ajoute-le avec `modifier_document_conversation` et `brouillon_inserer` sur la version choisie. Il reste ainsi dans le brouillon : les modifications suivantes le gardent.

**Retoucher le fichier fini.** Seulement si une image ne suffit pas (filigrane, mot de passe, formulaire) : importe le PDF avec `importer_fichier`, retouche-le, sors-le avec `download_files` et `path`. Fais-le en dernier, puis repars toujours du nouveau lien.


1. Un document neuf (titre, intertitres, listes, tableaux, blocs de code, formules LaTeX, images, page de garde et sommaire facultatifs) : utilise l'outil `generer_document` avec un titre, un contenu en Markdown en noir et blanc par défaut (une couleur discrète seulement si le sujet ou la personne le demande, `aplat: true` seulement pour de grands blocs demandés). Un document long s'écrit en plusieurs appels (`suite_a_venir` et `suite_du_document`) ; au-delà d'environ 15 pages ou pour un nombre de pages exact, utilise `generer_document_long` avec `format="pdf"` (tu écris le plan, le serveur rédige et compte les pages). L'outil gère aussi `orientation`, `marges_cm`, les blocs encadrés (`:::info`...), les colonnes (`:::colonnes 2`) et les graphiques (une ligne `:::graphique colonnes Titre`, ou `barres`, `ligne`, `camembert`, puis un tableau de nombres, puis `:::` ; jamais de chiffres inventés). Il renvoie le lien public du PDF, et le fichier est aussi rangé dans la bibliothèque de l'utilisateur. C'est le chemin le plus rapide.
2. Fusionner, couper, tourner des pages ou remplir un formulaire standard sur des PDF joints par l'utilisateur : utilise les outils dédiés, sans bac à sable. `fusionner_pdf` (2 à 20 PDF, dans l'ordre donné), `decouper_pdf` (plages de pages comme `["1-3", "4-6"]`, ou toutes les N pages), `tourner_pages_pdf` (90, 180 ou 270 degrés, toutes les pages ou certaines), `remplir_formulaire_pdf` (appelle-le d'abord sans valeurs pour lister les champs, puis une seconde fois avec les valeurs données par l'utilisateur). Chacun renvoie un nouveau fichier et laisse l'original intact. Un PDF protégé par mot de passe ne peut pas être ouvert par ces outils.
3. Ce que les outils ne font pas sur un fichier (filigrane, protection par mot de passe, reconnaissance de texte, écritures non latines, formulaire que l'outil ne sait pas remplir) : utilise le bac à sable de code, à partir de la section 2.

**Langage visuel.** Choisis toi-même le `langage` du document, selon le sujet et le public, et varie-le d'un document à l'autre : il change la STRUCTURE de la page (titres, page de garde, tableaux, citations, en-tête courant), pas seulement les couleurs. `classique` (trait sous les titres, page de garde d'origine, tableaux à traits fins (l'apparence d'origine)), `editorial` (filet au dessus des titres, titre centré, page de garde centrée, tableaux très légers, pas de trait d'en-tête), `moderne` (titres sur un bandeau de couleur, titre du document en bandeau, page de garde à bandeau, tableaux à en-tête plein), `entreprise` (barre verticale devant les titres, page de garde alignée à gauche, tableaux à en-tête plein), `magazine` (titres soulignés, titre du document en bandeau, page de garde à gauche, tableaux en grille, citations sur fond), `epure` (aucun ornement sur les titres, page de garde centrée, tableaux très légers), `vivant` (barre devant les titres, titre centré, page de garde encadrée, tableaux à en-tête plein, citations sur fond), `solennel` (titres centrés, page de garde encadrée, tableaux en grille). Sans choix, le serveur en tire un du titre. Une suite garde le langage du début, et chaque version de `autres_versions` prend un autre langage sauf si elle en nomme un. Même pour un style très particulier, le document part du générateur, et le code ne fait que les éléments qui lui manquent.

**Contrôle visuel et plusieurs versions.** Après chaque fabrication, le serveur regarde le rendu réel des pages. Une ligne « Attention : Le contrôle visuel du rendu signale ... » veut dire qu'un contenu touche le bord, qu'une page est vide ou que la dernière page ne contient presque rien : corrige le contenu et rappelle l'outil, une seule fois ; si le même problème revient, livre le fichier et dis-le à la personne. Plusieurs versions, toujours : propose dans `autres_versions` des styles bien différents, avec une autre police ; ce qui manque est complété par le serveur. Pour un document écrit en plusieurs appels, seul le début est décliné : présente les versions, attends le choix, puis écris la suite à partir du lien choisi. Recopie chaque lien en entier. Présente les versions avec leur lien et demande laquelle la personne préfère. Pour la bonne structure d'un CV, d'un rapport de stage, d'un examen ou d'un devis, lis le skill Modèles de documents.

## 2. Préparer le bac à sable

Utilise l'outil `gerer_execution_code`. S'il n'est pas disponible, demande la catégorie `execution_code` avec `demander_outils`.

Le bac à sable a en général déjà ces bibliothèques et ces programmes : n'installe rien et ne demande pas le réseau avant d'avoir vérifié.

1. Vérifie les bibliothèques en une commande : `python -c "import pypdf, reportlab, pdfplumber; print('ok')"`.
2. S'il en manque : `pip install pypdf reportlab pdfplumber`. Si l'installation échoue faute de réseau, utilise l'action `network`, puis `demander_acces_reseau` pour `pypi.org`. Si pip refuse parce que l'environnement est géré, crée un environnement virtuel : `python -m venv /home/user/venv`, puis utilise `/home/user/venv/bin/pip`.
3. Vérifie les programmes facultatifs : `which qpdf pdftotext pdftoppm tesseract ocrmypdf`. Ne suppose jamais qu'un d'eux est installé. N'utilise que ce que tu as trouvé, et ne prétends jamais avoir une fonction (OCR, rendu des pages) que tu n'as pas pu lancer.
4. Limites par défaut : une commande s'arrête au bout de 3 minutes (utilise `run_background` puis `command_status` pour un travail plus long), `run_command` accepte 10 000 caractères, un fichier ou un script ne doit pas dépasser 10 Mo. Pour un contenu long, ne l'écris jamais en JSON : un seul guillemet non échappé casse tout le fichier et coûte de nombreuses étapes à retrouver. Écris-le plutôt en Python simple (un fichier `contenu.py` de listes et de chaînes, un fichier par chapitre ou par section d'environ 8 000 caractères au plus, créé avec `write_file`) et garde court le script qui construit le PDF. Si un fichier de données ne se charge pas, lis le message d'erreur une seule fois, corrige cet endroit précis avec `edit_file`, et si cela échoue encore, réécris toute la partie fautive avec `write_file` au lieu de chercher plus loin. Ne passe jamais plus de deux étapes à diagnostiquer un fichier de données cassé.
5. Si rien ne marche, explique pourquoi et livre le document du générateur et dis ce qui manque.

## 3. Travailler sur une copie

Copie le fichier joint dans le bac à sable avec `importer_fichier`, en utilisant le vrai lien `url_fichier` affiché après la pièce jointe (n'en invente jamais un). N'écrase jamais l'original : enregistre le résultat sous un nouveau nom.

## 4. Opérations courantes

- **Nouveau PDF soigné** : reportlab Platypus (`SimpleDocTemplate`, `Paragraph`, `Table`) avec `pagesize=A4` et des marges de 2 cm. Les polices intégrées couvrent les accents d'Europe de l'Ouest mais pas les autres écritures (arabe, ou lettres du bambara comme ɛ ɔ ɲ ŋ). Pour celles-ci, cherche une police TTF sur le système (`fc-list`) et enregistre-la avec `pdfmetrics.registerFont`. S'il n'y en a aucune, dis-le à l'utilisateur.
- **Fusionner** : `PdfWriter`, puis `append` de chaque fichier dans l'ordre donné par l'utilisateur.
- **Découper ou extraire des pages** : un fichier de sortie par plage de pages demandée.
- **Pivoter** : `page.rotate(90)` sur les seules pages concernées.
- **Filigrane** : fabrique un PDF d'une page avec reportlab, puis `page.merge_page(...)` sur chaque page.
- **Remplir un formulaire** : liste d'abord les champs avec `reader.get_fields()` et montre-les à l'utilisateur. Ne remplis que les champs pour lesquels il a donné une valeur, puis appelle `writer.set_need_appearances_writer(True)` pour que les valeurs s'affichent.
- **Extraire du texte ou des tableaux** : `pdfplumber` (`extract_text`, `extract_tables`). Les tableaux d'un scan ne marchent pas sans OCR.
- **Protéger par mot de passe** : `writer.encrypt(...)`. Demande le mot de passe à l'utilisateur. N'en invente jamais un.
- **PDF scanné (sans couche de texte)** : OCR seulement si `tesseract` ou `ocrmypdf` a été trouvé. Si l'utilisateur veut seulement le lire, `lire_document_conversation` peut lire les pages scannées par reconnaissance de texte quand tu le demandes.

## 5. Vérifier avant de livrer

Rouvre le fichier produit avec pypdf : nombre de pages, taille des pages, texte de la première page, et champs remplis pour un formulaire. Pour une fusion, vérifie que le nombre total de pages est égal à la somme des fichiers d'entrée. Tu ne peux pas voir les pages rendues sauf si tu les as vraiment rendues, dis-le quand ce n'est pas le cas.

## 6. Livrer

Utilise l'action `download_files` avec le chemin de ce seul fichier. S'il dépasse la limite de téléchargement, dis-le au lieu de fournir un fichier tronqué.

Termine par une phrase décrivant le résultat (pages, ce qui a changé) et tes choix.

## Images

Seulement quand des images aideraient vraiment (pas pour un contrat, une lettre, un rapport simple, des chiffres). Quand tu juges que des images sont pertinentes, ajoute-les toi-même, sans le demander ; si la personne n'en veut pas, n'en mets aucune. Elles doivent être libres de droits : cherche-les avec `rechercher_image`, qui renvoie aussi des images du Web protégées, et garde seulement les résultats qui conviennent et dont la page d'origine est une banque ou une collection libre (Wikimedia Commons, Pixabay, Pexels, Unsplash, NASA, Library of Congress) ou indique une licence libre. Cite l'auteur quand la licence l'exige. Si rien de pertinent n'en sort, utilise un site d'images gratuites (le skill Conception d'interface en donne des exemples : cette liste n'est qu'un exemple, tu peux choisir tout autre site gratuit et légal qui convient). Vérifie d'abord que le site est joignable (action `network`) : les sites de la liste d'exemple le sont normalement déjà, utilise-les directement. Seulement pour un site non joignable, dis dans le chat lequel tu veux utiliser, puis appelle `demander_acces_reseau`. Télécharge chaque image choisie dans le workspace (moins de 2 Mo), ouvre-la avec `voir_image` et garde seulement celles qui correspondent à ce que dit la diapositive ou la section. N'utilise jamais `generer_image` pour un document sérieux : sa qualité est faible, réserve-la aux contenus légers et ludiques.

**Dessins.** Pour tout document neuf où des images ont leur place, cherche aussi des dessins avec `rechercher_image` et `dessin=true`, sans qu'on te le demande, et utilise ceux qui conviennent (libres de réutilisation, sans crédit sauf si le résultat en donne un). Ce sont des fichiers SVG : les générateurs Word, PDF et PowerPoint acceptent leur adresse telle quelle ; dans l'exécuteur de code, convertis-les d'abord en PNG.

## Regarder le résultat avant de livrer

Tu ne vois pas les pixels toi-même : une image peut être coupée, trop petite ou mal placée sans que tu le saches. Après avoir généré le fichier, et dès qu'il contient des images, appelle `gerer_execution_code` avec `action: "voir_image"` et `url_fichier` égal au lien renvoyé par l'outil de génération (ou `path` pour un PDF construit dans le bac à sable, cas habituel d'un PDF). `page` choisit la page ou la diapositive (à partir de 1). La réponse est le rendu réel avec une analyse écrite qui dit, pour l'image de cette page, si elle est entière ou coupée sur un bord et quelle part de la page elle occupe. Regarde chaque page ou diapositive qui a une image (au moins la première de chaque type, et toujours celles que la personne verra d'abord). Corrige ce qui ne va pas, regénère, puis regarde de nouveau : une image coupée sur un bord demande une autre taille ou position dans ton code ; une image sous environ un quart de la largeur de la page est trop petite, donc agrandis-la, ou retire l'image si elle ne se lit pas à cette taille. Ne dis jamais que le document est prêt avant d'avoir regardé ses images.
