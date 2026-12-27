# Génération de documents Word

[English version](GENERATION_WORD.md) · **Version française**

L'outil `generer_document_word` produit un fichier `.docx` à partir d'un titre et d'un texte markdown. Le code vit dans `core/generation_word_riche.py` (construction du fichier), `core/generation_documents.py` (stockage, aperçu PDF, relecture d'un document précédent) et `core/outils_generation_documents.py` (outil MCP et texte de description donné au modèle).

## Ce que le markdown peut contenir

| Élément | Écriture |
|---|---|
| Titres | `#` à `####` |
| Texte | `**gras**`, `*italique*`, `<u>souligné</u>`, `~~barré~~`, `` `code` ``, `[lien](https://...)` |
| Listes | puces (`- `) et numérotées (`1. `), sous-niveaux par indentation |
| Tableaux, citations, code, séparateurs | `\| a \| b \|`, `> `, blocs ```` ``` ````, `---` |
| Formules | `$x^2$` dans une phrase, `$$...$$` ou `\[...\]` sur leurs propres lignes, `\(...\)` |
| Images | `![légende](https://lien-public)` seule sur sa ligne |
| Saut de page | une ligne `\newpage` (ou `\pagebreak`, `<pagebreak>`, `[saut de page]`) |
| Alignement | `:::centre` (ou `:::droite`, `:::justifie`), des paragraphes, puis `:::` |

Les formules LaTeX sont converties en vraies équations Word (modifiables dans Word) avec les librairies `latex2mathml` et `mathml2omml`. Si une formule ne peut pas être convertie, son texte LaTeX reste tel quel dans le document. Un montant comme `5$ puis 10$` n'est jamais pris pour une formule.

## Options de l'outil

- `couleurs` : `{"principale", "accent", "texte"}`. Aucun thème n'est imposé : l'IA choisit les couleurs selon le contenu. Un texte illisible sur la page blanche est ajusté automatiquement. Sans couleur, une teinte est tirée du titre.
- `police`, `police_titres` : une des polices de `PARAMETRES["polices"]`.
- `page_de_garde` (avec `sous_titre`, `auteur`, `date`), `sommaire`, `langue` (`fr` ou `en` : langue des libellés ajoutés au document).
- `en_tete` : texte écrit en haut de chaque page (sauf sur la page de garde, qui garde son numéro de page), à donner au premier appel.
- `\tag{1.4}` à la fin d'une formule affichée : le numéro s'écrit à droite, la formule reste centrée. `formats` (`["docx", "pdf"]`) livre aussi un PDF fait à partir du même Word. `exigences` liste ce que la personne a demandé et que le serveur vérifie sur le fichier fini. Ces trois réglages sont décrits dans [Numéros d'équation, en-tête, PDF avec le Word et conformité](./GENERATION_CONFORMITE.fr.md).
- Le sommaire est une liste cliquable des titres (niveaux 1 à 3) avec des points de conduite et le vrai numéro de page. Le serveur convertit le fichier terminé avec LibreOffice (`core/pagination_word.py`), trouve la page de chaque titre et l'écrit dans le champ de numéro de page (`PAGEREF`). Un titre introuvable (par exemple avec une formule) garde un numéro vide, jamais un numéro inventé. Word recalcule les numéros seul (F9 ou impression), et ils peuvent différer un peu de la pagination de LibreOffice. Pour un document écrit en plusieurs appels, les numéros sont remplis au dernier appel.

## Documents longs

Un appel de l'outil est limité par la longueur de réponse du modèle. Un document long s'écrit donc en plusieurs appels :

1. Premier appel : titre, options et premières sections, avec `suite_a_venir=true`. Aucun aperçu PDF n'est converti et rien n'est rangé dans la bibliothèque.
2. Appels suivants : `suite_du_document` reçoit le lien renvoyé par l'appel précédent, `contenu_markdown` ne contient que les nouvelles sections. Couleurs, langue, page de garde et sommaire du début sont gardés, et le sommaire est refait avec tous les titres.
3. Dernier appel : `suite_a_venir=false`. Il livre le document final, son aperçu PDF et l'enregistre dans la bibliothèque de la personne.

Les couleurs des titres sont écrites deux fois : sur chaque style de titre (`Title`, `Subtitle`, `Heading 1` à `Heading 9`) et sur son style caractère lié (`Heading1Char`, `TitleChar`...). Word ignore le style lié, mais d'autres lecteurs l'appliquent par dessus le titre, dont `docx-preview`, le moteur du lecteur de Classinus : laissé tel quel, il gardait le bleu du modèle Word de base et tous les titres paraissaient bleus. `_aligner_styles_lies` (`core/generation_word_riche.py`) recopie chaque style de titre dans son style lié, et `TestStylesDeTitresSansBleuDuModele` échoue si un titre redevient bleu.\n\nLes couleurs, les polices et la langue sont mémorisées dans les propriétés du fichier (commentaires), pour que la suite garde le même style. Les fichiers des parties intermédiaires restent dans le stockage (`documents/<identifiant>.docx`) sans être rangés dans la bibliothèque.

## Textes écrits par le serveur dans le document

Les mots que le serveur ajoute lui-même (le titre du sommaire, le texte d'une image indisponible) ne sont pas dans le code. Ils sont lus dans la table Supabase `textes_documents` (colonnes `cle`, `langue`, `texte`, clé primaire `cle` + `langue`), une ligne par texte et par langue. Aujourd'hui : `sommaire` (`Sommaire` / `Table of contents`) et `image_indisponible` (avec `{alt}` remplacé par la légende de l'image). Pour changer un mot ou ajouter une langue, on modifie la table : aucun déploiement n'est nécessaire.

- La lecture passe par `core/textes_documents.py` : une seule requête pour toute la table, gardée en mémoire du serveur et rafraîchie en arrière plan (`TEXTES_DOCUMENTS_CACHE_SECONDS`, 300 par défaut). Un document n'attend jamais un rafraîchissement.
- Toute nouvelle clé porte sa version anglaise et sa version française, dans la même modification.
- Si la base est injoignable, les valeurs de repli de `PARAMETRES["libelles"]` servent et l'erreur va dans les journaux : un texte ne bloque jamais un document.
- Migration : `migrations/2026_12_12_textes_documents.sql`.

## Sécurité

- Les images sont téléchargées par le serveur : chaque adresse passe par `core/securite_url.py` (adresses internes refusées) puis par `core/requests_externe_sur.py` (adresse réellement jointe contrôlée, redirections comprises). Limites dans `PARAMETRES` : 8 Mo et 40 millions de pixels par image, 10 secondes par image, 20 images et 60 secondes au total par appel.
- `suite_du_document` n'accepte que le lien d'un fichier `documents/<identifiant>.docx` de notre propre stockage. Une autre adresse est refusée avant tout téléchargement.
- Une image ou un réglage qui pose problème ne fait jamais échouer le document : un texte de remplacement est inséré et un avertissement est renvoyé au modèle.

## Tests

`python -m unittest test_generation_word_riche -v`

## Tableaux, langue

La première ligne de chaque tableau se répète en haut de chaque page, et une ligne ne se coupe jamais entre deux pages. Le fichier déclare sa langue (`fr-FR` ou `en-US` selon l'option `langue`) pour que le correcteur de Word utilise le bon dictionnaire.

## Allure des documents

- Tableaux : traits fins dans une teinte de la couleur d'accent, aucune bordure verticale, cellules aérées, une ligne sur deux légèrement colorée.
- Titres espacés, trait sous les titres de niveau 1, barre à gauche des citations et des blocs de code, fond gris clair pour le code.
- Les puces utilisent le caractère `•` dans la police du texte : la police Symbol du modèle Word de base manque sur beaucoup d'appareils.
- Tous ces réglages sont dans `PARAMETRES`. Les couleurs viennent toujours du choix de l'IA.

## Formules et lecteurs

Le lecteur de Classinus (`docx-preview`) n'affiche ni `<m:limUpp>` ni `<m:acc>`. Après la conversion, les accents d'une lettre seule deviennent des signes combinants, les barres deviennent `<m:bar>`, les annotations libres (`\overset`) deux lignes empilées, les limites une fonction Word, et les indices à plusieurs éléments sont regroupés. Reste une limite du lecteur : une flèche sur plusieurs lettres (`\overrightarrow{AB}`) s'y affiche sous les lettres, alors que Word la place au dessus.

## Longs documents, mise en page et plus rien en code brut (17/12/2026)

### `generer_document_long` (core/document_long.py)
Pour des documents de 20 à 300 pages (Word, PDF ou Markdown), et pour de longues présentations de 30 à 300 diapositives (`format: "powerpoint"` : un chapitre est une section, `pages` est son nombre de diapositives, une page de titre de section est ajoutée automatiquement, les diapositives s'écrivent `## Titre` puis des puces courtes, et le nombre réel de diapositives du fichier .pptx est relu). L'IA du chat ne fournit que le plan (chapitres avec pages visées et courte consigne). Le serveur ensuite :
1. fait rédiger chaque chapitre par un modèle d'écriture, par réponses d'environ 1300 mots au plus, jusqu'à la longueur visée (une fin annoncée trop tôt ne clôt pas un chapitre qui n'a pas 75 % de sa cible) ;
2. assemble le fichier (saut de page entre les chapitres) et **compte les pages réelles** (conversion LibreOffice pour Word, le moteur de rendu pour le PDF) ;
3. si le fichier a moins de 92 % des pages voulues, rouvre chaque chapitre avec des mots en plus et recommence (2 fois au plus), puis livre en indiquant le nombre de pages réel.

Un appel travaille environ 200 secondes (`duree_appel_secondes`, au moins une étape) et rend l'avancement. L'état (plan, texte écrit) est gardé dans le stockage sous `documents-longs/<id>.json`, lisible seulement avec le bon `user_id` ; l'IA rappelle l'outil avec `reprise_id`. Le modèle d'écriture est celui que la personne a choisi dans le sélecteur, avec l'effort choisi (`core/modele_du_tour.py` le note en mémoire par conversation à l'arrivée d'un message ; l'outil le recopie dans l'état sauvegardé, donc tous les appels d'un même document l'utilisent). Si aucun modèle n'a été choisi, la variable d'environnement `CLASSINUS_MODELE_DOCUMENT_LONG` sert de secours (identifiant d'un modèle du catalogue), puis le modèle Groq principal. Limites : 40 chapitres, 25 pages par chapitre, 300 pages. Après chaque appel, la timeline du chat affiche l'avancement (par exemple « Long document : chapitre 4 sur 12 »).

### Comptage des pages dans les outils normaux
`generer_document_word` et `generer_document` acceptent `pages_demandees` : au dernier appel le serveur compte les pages réelles et dit à l'IA combien il en manque.

### Mise en page
Options `orientation`, `marges_cm`, `taille_police_pt`, `interligne` (gardées quand on continue un document). Blocs markdown fermés par `:::` : encadrés colorés (`:::info`, `:::astuce`, `:::attention`, `:::danger`, `:::succes`, `:::definition`, `:::exemple`, `:::encadre <couleur hexa>`), bandeau plein (`:::bandeau`), colonnes (`:::colonnes 2|3` avec `|||` entre les colonnes). Dans Word, les colonnes sont des sections continues et les encadrés un fond de paragraphe avec une barre à gauche.

### Plus rien en code brut (core/normalisation_document.py)
Avant la fabrication, le markdown est remis au propre : les environnements LaTeX (`align`, `equation`, `gather`...) deviennent des formules affichées, les commandes de texte LaTeX (`\textbf`, `\section`, `\item`) deviennent du markdown, les listes de tâches, `==surlignage==` et le HTML courant (`<br>`, `<sub>`, `<sup>`, `<div>`, `<b>`) sont convertis. Les formules fonctionnent aussi dans les titres, le gras et l'italique. Les blocs de code ne sont jamais touchés.

### Vraies notes de bas de page et filigrane (20/12/2026)
- **Notes de bas de page** (`core/notes_bas_de_page_word.py`, `extraire_notes` dans `core/normalisation_document.py`) : `[^nom]` dans le texte et `[^nom]: texte` sur sa propre ligne deviennent de vraies notes Word (`word/footnotes.xml`, styles `footnote text` et `footnote reference`, séparateurs déclarés dans les réglages). Word les numérote seul. Un nom employé deux fois (un `[^1]` par chapitre dans un long document) relie chaque appel à la définition qui le suit de plus près, à défaut la dernière qui le précède. Un appel sans définition reste tel quel, une définition sans appel est écartée, et l'outil signale les deux. Quand un document continue, les nouvelles notes prolongent les numéros de la partie existante. Les blocs de code et le code en ligne ne sont jamais touchés. PDF et Markdown gardent les exposants avec la liste à la fin.
- **Filigrane** (`core/filigrane_word.py`, option `filigrane` de `generer_document_word`) : une forme de texte dans l'en-tête de la première section, en diagonale derrière le texte, comme Insertion > Filigrane de Word. Les sections suivantes partagent cet en-tête : toutes les pages l'ont, page de garde comprise. 40 caractères au plus. Donné au premier appel seulement, gardé quand le document continue. Réglages dans `PARAMETRES["filigrane"]` (couleur, opacité, rotation, taille). Pas encore disponible dans `generer_document_long`.
- Tests : `python -m pytest tests/test_notes_filigrane_word.py`

Tests : `python -m unittest test_document_long -v`

## Langages visuels : `langage` (21 décembre 2026)

Word et PDF partagent le catalogue de `core/langages_documents.py` (mêmes noms que les présentations, pour qu'une présentation, un Word et un PDF sur un même sujet puissent partager une identité). Un langage change la structure de la page, pas seulement les couleurs : titres (trait, barre verticale, bandeau, filet au dessus, centrés, sans ornement), titre du document, page de garde (à filet épais, à gauche, centrée, à bandeau, encadrée), tableaux (traits fins, en-tête plein, grille, très légers), citations (barre ou fond teinté) et en-tête courant (trait ou aucun).

| Langage | Ce qui change |
|---|---|
| `classique` | trait sous les titres, page de garde à filet épais, tableaux à traits fins (l'apparence d'origine) |
| `editorial` | filet au dessus des titres, titre centré, page de garde centrée, tableaux très légers, pas de trait d'en-tête |
| `moderne` | titres sur un bandeau de couleur, titre du document en bandeau, page de garde à bandeau, tableaux à en-tête plein |
| `entreprise` | barre verticale devant les titres, page de garde alignée à gauche, tableaux à en-tête plein |
| `magazine` | titres soulignés, titre du document en bandeau, page de garde à gauche, tableaux en grille, citations sur fond |
| `epure` | aucun ornement sur les titres, page de garde centrée, tableaux très légers |
| `vivant` | barre devant les titres, titre centré, page de garde encadrée, tableaux à en-tête plein, citations sur fond |
| `solennel` | titres centrés, page de garde encadrée, tableaux en grille |
| `grille` | style suisse : grand titre aligné à gauche, grands numéros de partie dans une large marge, filets horizontaux |
| `revue` | mise en page de magazine : empattements, titres centrés en italique, lettrine et deux colonnes pour les longs passages, citations en grand (pas de lettrine en PDF) |
| `dossier` | dossier technique : garde sobre, page d'avis et de signatures, parties numérotées, tableaux quadrillés |
| `rapport` | Word : modèle dessiné (`modeles_documents/rapport.docx`), couverture en aplat de couleur, tableaux à en-tête plein. Choisi seulement sur demande du modèle, jamais tiré du titre |

`grille`, `revue` et `dossier` (27 décembre 2026) sont composés dans `core/styles_composes_word.py`. Les numéros de partie sont la numérotation automatique de Word, absente si un titre porte déjà son numéro. Un Word sans `langage` est tiré de `AUTOMATIQUES_WORD` : tous les langages sauf `moderne`, `entreprise` et `magazine`, dont les pages de garde se ressemblent sans aplat de couleur, et `rapport`. Ils restent disponibles sur demande.

- **Word :** `_habiller_langage` et `_habiller_titre_de_garde` dans `core/generation_word_riche.py` écrivent de vrais styles (titres, titre, citation) et une mise en forme directe sur la page de garde : tout reste modifiable dans Word.
- **PDF :** `core/langages_documents.py` (`css`) ajoute des règles CSS après celles d'origine. Le langage classique n'ajoute rien.
- **Choix :** le modèle passe `langage` (`generer_document_word`, `generer_document`, `generer_document_long`). Sans lui, le serveur en tire un du titre. Une suite garde le langage gardé dans les propriétés du fichier (Word) ou dans la source stockée (PDF) ; un document fait avant cette fonction reste `classique`. Chaque version de `autres_versions` prend le langage suivant sauf si elle en nomme un.
- **Mode libre :** seulement quand la personne veut plus de variété après une première livraison, le modèle construit le fichier lui-même dans le bac à sable. Jamais en premier.
- **Tests :** `tests/test_langages_documents.py`.

## Page de garde, tableaux et sommaire

- **Page de garde** (`core/page_de_garde_word.py`) : titre en grand dans le tiers haut, sous-titre, auteur et date en bas de page. Le langage visuel choisit la composition. Uniquement des paragraphes, pour que le texte reste modifiable.
- **Tableaux** (`core/tableaux_word.py`) : toute la largeur utile, chaque colonne selon son contenu.
- **Encadré « info »** : couleur d'accent du document. Les encadrés astuce, succès, attention et danger gardent leur couleur.
- **Sommaire** : jusqu'à 8 entrées, il partage sa page avec le début du texte.

## Modèle « rapport » et graphiques

- **Modèle « rapport »** (`core/modele_rapport_word.py`) : la couverture et les styles viennent de `modeles_documents/rapport.docx`, recoloré aux couleurs du document. `scripts/construire_modele_rapport.py` reconstruit ce fichier.
- **Graphiques** (`core/graphiques_word.py`) : un bloc `:::graphique colonnes Titre` (ou `barres`, `ligne`, `camembert`) suivi d'un tableau, fermé par `:::`, donne un vrai graphique Word modifiable avec une légende numérotée.
- **Tests :** `tests/test_modele_rapport_word.py`, `tests/test_graphiques_word.py`.
