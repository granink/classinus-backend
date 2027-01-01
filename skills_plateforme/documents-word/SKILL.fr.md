> [English version](./SKILL.md) · **Version française**

---
name: "Documents Word"
description: "Méthode officielle Classinus pour créer ou modifier un document Word (.docx) propre : titres, listes, tableaux, pagination, mise en page A4. À lire avant de produire un fichier .docx."
---

# Documents Word (.docx)

À utiliser quand l'utilisateur veut un fichier Word, à créer ou à modifier. Pour un texte à lire dans la réponse, ne fabrique pas de fichier.

## 1. Créer un nouveau document : utilise generer_document_word

C'est la façon normale de créer un document Word. Aucun bac à sable et aucune installation ne sont nécessaires. Les documents sont en noir et blanc par défaut : n'ajoute une couleur discrète que si le sujet s'y prête ou si la personne la demande, et `aplat: true` dans les couleurs seulement si elle veut de grands blocs de couleur. Choisis la police selon le contenu. L'outil gère les titres, les listes, les tableaux, les formules LaTeX en vraies équations Word, les images par adresse publique, la page de garde, le sommaire cliquable, les pages A4 numérotées et les longs documents construits en plusieurs appels. Pour un document de plus de 1500 mots environ, appelle-le d'abord avec le titre, les options et les premières sections (`suite_a_venir=true`), puis rappelle-le avec `suite_du_document` égal à l'URL renvoyée, autant de fois que nécessaire, et mets `suite_a_venir=false` seulement au dernier appel.

**Documents très longs (plus de 15 pages environ, un nombre de pages précis, un livre, un cours complet, un mémoire) : utilise `generer_document_long`.** Tu n'écris que le plan : une liste de chapitres `{titre, pages, consigne}` dont les pages font le total demandé (100 pages = par exemple 12 chapitres d'environ 8 pages), et un `brief` (public, ton, contraintes). Le serveur rédige les chapitres un par un, compte les pages réelles du fichier, ajoute du contenu s'il en manque, puis assemble le fichier Word, PDF ou Markdown. Chaque appel travaille environ 3 minutes et renvoie l'avancement (« 4 chapitres sur 12 ») : rappelle-le tout de suite avec `reprise_id` jusqu'au lien final. Préviens l'utilisateur en une phrase que cela prend plusieurs minutes. Si la réponse dit que le nombre visé n'est pas atteint, dis-le ; n'annonce jamais un nombre de pages que le fichier n'a pas.

**Mise en page que l'outil maîtrise** (Word et PDF) : `orientation` (portrait ou paysage), `marges_cm`, `taille_police_pt`, `interligne`, `page_de_garde`, `sommaire` ; et dans le markdown : `:::info`, `:::astuce`, `:::attention`, `:::danger`, `:::succes`, `:::definition`, `:::exemple` ou `:::encadre 2F6FB3` pour un bloc encadré à fond coloré, `:::bandeau` pour un bandeau plein, `:::theoreme` pour un théorème, `:::colonnes 2` pour du texte en plusieurs colonnes (il coule seul d'une colonne à l'autre ; `|||` sert seulement à forcer un changement de colonne), chaque bloc fermé par `:::`, et `\newpage`. Autres réglages : `en_tete` (texte écrit en haut de chaque page, sauf sur la page de garde, à donner au premier appel), `\tag{1.4}` à la fin d'une formule affichée pour la numéroter à droite, `formats` (`["docx", "pdf"]`) pour livrer aussi un PDF fait à partir du même Word, et `exigences` (voir plus bas). Si l'utilisateur veut un nombre de pages exact dans un document normal, passe `pages_demandees` au dernier appel : le serveur compte les pages et te dit ce qui manque.

**Graphiques (Word et PDF).** Pour comparer des chiffres ou montrer une évolution, écris une ligne `:::graphique colonnes Titre du graphique` (types : `colonnes`, `barres`, `ligne`, `camembert`), puis un tableau (première colonne : les catégories, chaque colonne suivante : une série, des nombres seulement), puis une ligne `:::`. Un fichier Word reçoit un vrai graphique modifiable, un PDF reçoit le graphique dessiné, les deux avec une légende numérotée. Un camembert prend une seule série. N'invente jamais de chiffres pour faire un graphique.

**Rien ne reste en code brut.** Le LaTeX (`$x^2$`, `$$...$$`, `\begin{align}`, `\textbf{}`), le HTML (`<br>`, `<sub>`, `<sup>`), les listes de tâches (`- [ ]`) et le surlignage `==texte==` sont convertis, y compris dans les titres, le gras et les tableaux. Écris les formules en LaTeX entre dollars, jamais en texte simple.

**Notes de bas de page et filigrane.** Pour une vraie note de bas de page Word, mets `[^nom]` dans le texte à l'endroit de l'appel et `[^nom]: texte de la note` sur sa propre ligne (n'importe où, souvent à la fin de la section ou du document). Word numérote seul les notes en bas de page, et le texte de la note peut contenir du gras, de l'italique, des liens et des formules. Un nom par note ; chaque appel doit avoir sa définition et chaque définition son appel, sinon l'outil le signale. À utiliser pour les sources et références d'un document académique, juridique ou sourcé. Dans un PDF, la même écriture donne des numéros en exposant avec la liste des notes à la fin. `filigrane` (Word seulement) pose un mot en diagonale derrière le texte de toutes les pages, comme « Brouillon » ou « Confidentiel » (40 caractères au plus) ; à donner au premier appel, il est gardé quand le document continue ; à laisser vide sauf demande de l'utilisateur.

**Langage visuel.** Choisis toi-même le `langage` du document, selon le sujet et le public, et varie-le d'un document à l'autre : il change la STRUCTURE de la page (titres, page de garde, tableaux, citations, en-tête courant), pas seulement les couleurs. `classique` (trait sous les titres, page de garde à filet épais, tableaux à traits fins (l'apparence d'origine)), `editorial` (filet au dessus des titres, titre centré, page de garde centrée, tableaux très légers, pas de trait d'en-tête), `moderne` (titres sur un bandeau de couleur, titre du document en bandeau, page de garde à bandeau, tableaux à en-tête plein), `entreprise` (barre verticale devant les titres, page de garde alignée à gauche, tableaux à en-tête plein), `magazine` (titres soulignés, titre du document en bandeau, page de garde à gauche, tableaux en grille, citations sur fond), `epure` (aucun ornement sur les titres, page de garde centrée, tableaux très légers), `vivant` (barre devant les titres, titre centré, page de garde encadrée, tableaux à en-tête plein, citations sur fond), `solennel` (titres centrés, page de garde encadrée, tableaux en grille), `rapport` (pour un rapport, un bilan ou une étude : modèle dessiné, couverture en aplat de couleur, tableaux à en-tête plein). Sans choix, le serveur en tire un du titre. Une suite garde le langage du début, et chaque version de `autres_versions` prend un autre langage sauf si elle en nomme un. Mode libre : seulement quand la personne, après une première livraison, veut encore plus de variété ou un style très particulier que ces langages ne donnent pas, construis alors le fichier toi-même dans le bac à sable. Jamais d'emblée.

**Contrôle visuel et plusieurs versions.** Après chaque fabrication, le serveur regarde le rendu réel des pages. Une ligne « Attention : Le contrôle visuel du rendu signale ... » veut dire qu'un contenu touche le bord, qu'une page est vide ou que la dernière page ne contient presque rien : corrige le contenu et rappelle l'outil, une seule fois ; si le même problème revient, livre le fichier et dis-le à la personne. Plusieurs versions, toujours : propose dans `autres_versions` des styles bien différents, avec une autre police ; ce qui manque est complété par le serveur. Pour un document écrit en plusieurs appels, seul le début est décliné : présente les versions, attends le choix, puis écris la suite à partir du lien choisi. Recopie chaque lien en entier. Présente les versions avec leur lien et demande laquelle la personne préfère. Pour la bonne structure d'un CV, d'un rapport de stage, d'un examen ou d'un devis, lis le skill Modèles de documents.

**Demande précise de mise en page ou de contenu (type revue, cours, traité, rapport chiffré).** Quand la personne exige quelque chose de précis, quatre gestes :

1. Recopie ses exigences dans `exigences` au premier appel, sous cette forme : `colonnes:2`, `pdf`, `sommaire`, `page_de_garde`, `paysage`, `en_tete`, `equations_numerotees`, `interdit:<phrase qui ne doit jamais apparaître>`. Une demande d'une autre forme (par exemple « démonstrations complètes ») peut y figurer en toutes lettres : le serveur te la rappelle sans pouvoir la vérifier. Après la fabrication, le serveur compare le fichier à cette liste. Une ligne « Attention : La vérification de conformité à la demande signale ... » dit ce qui manque : corrige et rappelle l'outil, une seule fois.
2. Calculs et simulations : lance-les d'abord dans le bac à sable (`gerer_execution_code`), puis écris dans le document les vrais résultats. Aucun chiffre inventé ; le code utilisé peut figurer dans un bloc de code.
3. Écris tout ce qui est demandé : une démonstration se rédige étape par étape, jamais remplacée par un renvoi comme « on peut montrer que ». Pour un long document, écris-le en plusieurs appels ou utilise `generer_document_long`.
4. Regarde le rendu avant de livrer : `gerer_execution_code` avec `action: "voir_image"` et `url_fichier` égal au lien du Word, sur la première page puis sur une page du milieu. Vérifie les colonnes, les formules et l'en-tête.

Exemple complet, type revue : deux colonnes, théorème, équation numérotée, Word et PDF. Appel avec `en_tete="Titre court"`, `formats=["docx", "pdf"]` et `exigences=["colonnes:2", "pdf", "en_tete", "equations_numerotees", "interdit:on peut montrer que"]`. Le titre et le résumé restent en pleine largeur avant les colonnes ; un tableau large se met entre deux blocs de colonnes (ferme avec `:::`, écris le tableau, rouvre avec `:::colonnes 2`) :

````markdown
# Résumé

Ce traité présente l'estimateur intra et son biais. Le résumé reste en pleine largeur.

| Symbole | Signification |
|---|---|
| $y_{it}$ | variable dépendante |
| $\eta_i$ | effet individuel |

:::colonnes 2

## 1. L'estimateur intra

Le texte coule seul d'une colonne à l'autre, sans rien d'autre à écrire.

:::definition
**Définition 1.1.** L'estimateur intra est celui des moindres carrés sur les écarts à la moyenne individuelle.
:::

$$\hat\beta_{FE}=\left(\sum_i \ddot X_i'\ddot X_i\right)^{-1}\sum_i \ddot X_i'\ddot y_i \tag{1.1}$$

:::theoreme
**Théorème 1.2** (consistance). Sous H1 à H3, $\hat\beta_{FE}\to\beta$ en probabilité.
:::

**Démonstration.** Étape 1 : on écrit $\hat\beta_{FE}-\beta$ comme une moyenne. Étape 2 : la loi des grands nombres donne la limite.

:::attention
**Piège.** Avec une variable dépendante retardée, le biais vaut $-1/T$.
:::

:::

## 2. Application

Pleine largeur de nouveau si besoin.
````

N'utilise le bac à sable (section 2) que pour calculer ou simuler avant d'écrire, et pour ce que l'outil ne sait pas faire (un modèle ou un fichier Word fourni par l'utilisateur, une mise en page libre).

## 2. Règles d'écriture, et le bac à sable si besoin

Écris dans la langue de l'utilisateur, avec de vrais titres (jamais un paragraphe en gras qui imite un titre), de vraies listes et de vrais tableaux, et une idée par section. Dans un rapport ou une proposition, le titre d'une partie d'analyse énonce sa conclusion (« La rétention a gagné 13 points » plutôt que « Indicateurs »), seulement quand le contenu la prouve ; introduction, conclusion, annexes et intitulés imposés gardent leur nom.

Dans le bac à sable (gerer_execution_code) :

1. Vérifie la bibliothèque : `python -c "import docx; print(docx.__version__ if hasattr(docx, '__version__') else 'ok')"`.
2. Si elle manque, installe-la : `pip install python-docx`. Si l'installation échoue faute de réseau, appelle l'action network, puis demander_acces_reseau pour pypi.org si besoin. Si pip refuse à cause d'un environnement géré, crée un environnement virtuel : `python -m venv /home/user/venv` puis `/home/user/venv/bin/pip install python-docx`.

Limites à respecter : une commande dure 3 minutes au plus, run_command accepte 10000 caractères, un fichier ou un script ne dépasse pas 10 Mo. Pour un long document, n'écris jamais le contenu en JSON : un seul guillemet non échappé casse tout le fichier et coûte de nombreuses étapes à retrouver. Écris plutôt le contenu en Python simple (un fichier `contenu.py` de listes et de chaînes, un fichier par chapitre ou par section d'environ 8 000 caractères au plus, créé avec `write_file`) et garde court le script qui construit le document. Si un fichier de données ne se charge pas, lis le message d'erreur une seule fois, corrige cet endroit précis avec `edit_file`, et si cela échoue encore, réécris toute la partie fautive avec `write_file` au lieu de chercher plus loin. Ne passe jamais plus de deux étapes à diagnostiquer un fichier de données cassé.

Installe tout en une seule commande au début (par exemple `pip install python-docx reportlab`), pas une bibliothèque par étape. Si l'utilisateur veut aussi un PDF, fabrique les deux fichiers depuis le même contenu dans le même script : si LibreOffice est présent (`which soffice`), convertis le Word avec `soffice --headless --convert-to pdf`, sinon utilise reportlab directement.

- Page A4 avec marges de 2,5 cm : `section.page_width = Mm(210)`, `section.page_height = Mm(297)`, marges en Cm(2.5). La valeur par défaut de python-docx est Letter.
- Police du texte courant réglée une fois sur le style Normal (par exemple Calibri 11), jamais run par run.
- Titres avec les vrais styles : `doc.add_heading(texte, level=1)` pour 1, 2 et 3. Jamais un paragraphe en gras qui imite un titre, sinon le sommaire et la navigation ne marchent pas.
- Listes avec les styles `List Bullet` et `List Number`. Jamais de puce tapée à la main ("•", "-", "1.").
- Tableaux : `doc.add_table(rows, cols)` avec le style `Table Grid`, première ligne en gras, largeurs de colonnes fixées, texte aligné à gauche et nombres à droite.
- Espacement : règle `paragraph_format.space_after` sur le style. Jamais de paragraphes vides pour espacer. Saut de page avec `doc.add_page_break()` seulement quand il est voulu.
- Images : `doc.add_picture(chemin, width=Cm(14))` au maximum, jamais plus large que la zone de texte.
- Numéros de page : ajoute un champ PAGE dans le pied de page (élément XML `w:fldSimple` avec `w:instr="PAGE"`), centré.
- Langue : écris le document dans la langue de l'utilisateur, avec la typographie de cette langue.

## 3. Modifier un document existant

Ne recrée jamais un fichier existant pour le modifier, sauf si la personne demande de le refaire. Si un outil ne sait pas faire le changement, fais-le sur le même fichier dans le bac à sable.

Pour convertir un Word, Excel ou PowerPoint en PDF, ou reprendre un ancien format (.doc, .xls, .ppt), n'ouvre pas le bac à sable : `modifier_document_conversation` avec `{"action": "convertir_pdf"}` (seule ou en dernière opération) ou `{"action": "convertir"}`.

Choisis la méthode la plus simple qui convient :

- Pour remplacer un texte, ajouter ou supprimer un paragraphe, un titre ou un tableau, changer la mise en forme (gras, couleurs, taille, police, alignement), colorer un tableau, insérer une image ou un graphique, appelle `modifier_document_conversation` avec le lien réel `url_fichier`. Aucun bac à sable n'est nécessaire, l'original reste intact et rien d'autre ne change dans le fichier. Lis d'abord le fichier avec `lire_document_conversation` pour connaître son contenu exact.
- Seulement pour ce que cet outil ne sait pas faire (mise en page, en-têtes et pieds de page, déplacement d'éléments), suis les étapes du bac à sable ci-dessous.

1. Copie le fichier joint dans le bac à sable avec l'action importer_fichier (url_fichier : le lien réel indiqué après le fichier, jamais inventé).
2. Ouvre-le avec `Document(chemin)` et modifie seulement ce qui est demandé : les styles, en-têtes et pieds de page existants restent.
3. Enregistre sous un nouveau nom. L'original reste intact.

## 4. Vérifier avant de livrer (bac à sable seulement)

Tu ne peux pas voir le rendu dans ce bac à sable : vérifie par le contenu. Rouvre le fichier produit et affiche la liste des titres avec leur niveau, le nombre de tableaux et d'images, et signale tout paragraphe vide ou titre sans texte. Relis le texte pour les fautes. Dis honnêtement à l'utilisateur que tu n'as pas pu contrôler la mise en page à l'œil si c'est le cas.

## 5. Livrer

Avec l'outil, donne le lien renvoyé, et aussi celui de la ligne « Version PDF » quand la réponse en contient une. Depuis le bac à sable, utilise l'action download_files avec path vers ce seul fichier : il reçoit son propre lien. Si le fichier dépasse la limite de taille de téléchargement, dis-le au lieu de livrer un fichier coupé. Termine par une phrase : ce que contient le document et ce que tu as choisi (format, polices).

## Images

Seulement quand des images aideraient vraiment (pas pour un contrat, une lettre, un rapport simple, des chiffres). Quand tu juges que des images sont pertinentes, ajoute-les toi-même, sans le demander ; si la personne n'en veut pas, n'en mets aucune. Elles doivent être libres de droits : cherche-les avec `rechercher_image`, qui renvoie aussi des images du Web protégées, et garde seulement les résultats qui conviennent et dont la page d'origine est une banque ou une collection libre (Wikimedia Commons, Pixabay, Pexels, Unsplash, NASA, Library of Congress) ou indique une licence libre. Cite l'auteur quand la licence l'exige. Si rien de pertinent n'en sort, utilise un site d'images gratuites (le skill Conception d'interface en donne des exemples : cette liste n'est qu'un exemple, tu peux choisir tout autre site gratuit et légal qui convient). Vérifie d'abord que le site est joignable (action `network`) : les sites de la liste d'exemple le sont normalement déjà, utilise-les directement. Seulement pour un site non joignable, dis dans le chat lequel tu veux utiliser, puis appelle `demander_acces_reseau`. Télécharge chaque image choisie dans le workspace (moins de 2 Mo), ouvre-la avec `voir_image` et garde seulement celles qui correspondent à ce que dit la diapositive ou la section. N'utilise jamais `generer_image` pour un document sérieux : sa qualité est faible, réserve-la aux contenus légers et ludiques.

**Dessins.** Pour tout document neuf où des images ont leur place, cherche aussi des dessins avec `rechercher_image` et `dessin=true`, sans qu'on te le demande, et utilise ceux qui conviennent (libres de réutilisation, sans crédit sauf si le résultat en donne un). Ce sont des fichiers SVG : les générateurs Word, PDF et PowerPoint acceptent leur adresse telle quelle ; dans l'exécuteur de code, convertis-les d'abord en PNG.

## Regarder le résultat avant de livrer

Tu ne vois pas les pixels toi-même : une image peut être coupée, trop petite ou mal placée sans que tu le saches. Après avoir généré le fichier, et dès qu'il contient des images, appelle `gerer_execution_code` avec `action: "voir_image"` et `url_fichier` égal au lien renvoyé par l'outil de génération (ou `path` pour un fichier construit dans le bac à sable). `page` choisit la page ou la diapositive (à partir de 1). La réponse est le rendu réel avec une analyse écrite qui dit, pour l'image de cette page, si elle est entière ou coupée sur un bord et quelle part de la page elle occupe. Regarde chaque page ou diapositive qui a une image (au moins la première de chaque type, et toujours celles que la personne verra d'abord). Corrige ce qui ne va pas, regénère, puis regarde de nouveau : une image coupée sur un bord demande `cadrage: "entiere"` ou une autre `position` ; une image sous environ un quart de la largeur de la page ou de la surface de la diapositive est trop petite, donc augmente `taille`, ou retire l'image si elle ne se lit pas à cette taille. Ne dis jamais que le document est prêt avant d'avoir regardé ses images. Pour un document à colonnes, à équations numérotées ou à en-tête, regarde de la même façon la première page et une page du milieu.
