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

Colonnes (Word et PDF) : quand la personne demande le texte sur deux ou trois colonnes, l'IA donne `exigences: ["colonnes:2"]` (ou `colonnes:3`) au premier appel. L'exigence est gardée dans les options du document et le serveur met lui-même le corps en colonnes à l'assemblage, dans les deux formats. Les blocs de colonnes écrits par le rédacteur sont alors dépliés, pour que tout le document suive la même mise en page.

### `generer_document_long` (core/document_long.py)
Pour des documents de 20 à 300 pages (Word, PDF ou Markdown), et pour de longues présentations de 30 à 300 diapositives (`format: "powerpoint"` : un chapitre est une section, `pages` est son nombre de diapositives, une page de titre de section est ajoutée automatiquement, les diapositives s'écrivent `## Titre` puis des puces courtes, et le nombre réel de diapositives du fichier .pptx est relu). L'IA du chat ne fournit que le plan (chapitres avec pages visées et courte consigne). Le serveur ensuite :
1. fait rédiger chaque chapitre par un modèle d'écriture, un chapitre par réponse quand le plafond du modèle le permet, jusqu'à la longueur visée (une fin annoncée trop tôt ne clôt pas un chapitre qui n'a pas 75 % de sa cible) ;
2. assemble le fichier (saut de page entre les chapitres) et **compte les pages réelles** (conversion LibreOffice pour Word, le moteur de rendu pour le PDF) ;
3. si le fichier a moins de 92 % des pages voulues, rouvre chaque chapitre avec des mots en plus et recommence (2 fois au plus), puis livre en indiquant le nombre de pages réel.

L’écriture se fait en arrière-plan (`core/document_long_fil.py`) : l’outil rend la main tout de suite, un fil du serveur écrit, livre et range le fichier dans la bibliothèque, même page fermée. Un appel avec `reprise_id` rend l’avancement ou le lien ; il reprend aussi un document arrêté ou en échec, et `arreter=true` l’arrête à la fin de l’étape en cours. La carte du chat utilise `GET /api/documents-longs/{id}`, `POST .../arreter` et `POST .../reprendre`. Après un redémarrage, les documents en cours reprennent au dernier enregistrement. Réglages : `DOCUMENT_LONG_SIMULTANES` (2), `DOCUMENT_LONG_ATTENTE_MAX_S` (3600), `DOCUMENT_LONG_BATTEMENT_S` (30), `DOCUMENT_LONG_PERIME_S` (150), `DOCUMENT_LONG_ESSAIS_MAX` (4), `DOCUMENT_LONG_DELAI_ESSAI_S` (10), `DOCUMENT_LONG_SILENCE_MAX_S` (900, silence maximal d’un modèle). L'état (plan, texte écrit) est gardé dans le stockage sous `documents-longs/<id>.json`, lisible seulement avec le bon `user_id` ; l'IA rappelle l'outil avec `reprise_id`. Le modèle d'écriture est celui que la personne a choisi dans le sélecteur, avec l'effort choisi (`core/modele_du_tour.py` le note en mémoire par conversation à l'arrivée d'un message ; l'outil le recopie dans l'état sauvegardé, donc tous les appels d'un même document l'utilisent). Si aucun modèle n'a été choisi, la variable d'environnement `CLASSINUS_MODELE_DOCUMENT_LONG` sert de secours (identifiant d'un modèle du catalogue), puis le modèle Groq principal. Limites : 40 chapitres, 25 pages par chapitre, 300 pages. Après chaque appel, la timeline du chat affiche l'avancement (par exemple « Long document : chapitre 4 sur 12 »).

Livraison (`core/document_long_livraison.py`) : quand le fichier est prêt, il est rangé dans la bibliothèque, ajouté comme nouveau message dans la conversation (après la réponse encore en cours) et annoncé par une notification dans l’application et sur l’appareil. L’échec d’une action ne bloque jamais les autres ; chacune est notée dans `etat["livraison"]`. Une conversation supprimée n’est pas recréée. Un échec définitif de rédaction envoie aussi une notification. `GET /api/documents-longs` liste les documents livrés (onglet Documents de Mes créations). Réglages : `DOCUMENT_LONG_ATTENTE_TOUR_S` (900), `DOCUMENT_LONG_PAUSE_TOUR_S` (5).

Propositions (`core/document_long_propositions.py`) : à partir de 40 pages visées, le serveur écrit d'abord en parallèle 3 propositions (plan court et début), chacune avec un angle imposé, montre sur la carte combien sont prêtes (elles n'attendent pas de place d'écriture), puis attend le choix (dans le chat, sur les fichiers proposés ou par une réponse). La miniature détaillée et la feuille de style sont écrites après le choix. La personne est prévenue par une notification ; sans réponse, rien n'est rédigé. Avec moins de 2 propositions réussies, le plan d'origine est rédigé. Routes : `POST /api/documents-longs/{id}/choisir` (`numero`) et `POST .../autres-propositions`. Suivi : `GET /api/documents-longs/{id}` renvoie les titres et l'avancement de chaque chapitre, `GET .../chapitres/{numero}` le texte d'un chapitre terminé. `GET /api/documents-longs` liste aussi les documents pas encore livrés (`en_cours`), repérés sous `documents-longs-comptes/<compte>/`. L'outil accepte `choix_proposition`, `autres_propositions` et `ecrire_directement`. Réglages : `DOCUMENT_LONG_PROPOSITIONS` (1), `DOCUMENT_LONG_PROPOSITIONS_PAGES_MIN` (40), `DOCUMENT_LONG_PROPOSITIONS_NOMBRE` (3, de 2 à 5), `DOCUMENT_LONG_PROPOSITIONS_EXTRAIT_MOTS` (250), `DOCUMENT_LONG_PROPOSITIONS_ESSAIS` (2), `DOCUMENT_LONG_PROPOSITIONS_RELANCES_MAX` (2), `DOCUMENT_LONG_PROPOSITIONS_ANGLES` (liste parmi pedagogique, analytique, synthetique, pratique, narratif), `DOCUMENT_LONG_MODELE_PROPOSITIONS` (sinon le modèle de la personne).

Relecture finale (`core/document_long_relecture.py`) : après la fabrication du fichier, les contradictions et répétitions entre chapitres sont repérées et seuls les chapitres signalés sont corrigés.

### Mémoire structurée d’un long document

En plus de `pages` et `consigne`, chaque chapitre du plan peut porter une `miniature` (rôle, résumé, points clés, ce qu’il couvre, ce qui appartient à un autre chapitre, termes qu’il définit, blocs voulus). L’outil accepte aussi `feuille_de_style` (commune à tout le document) et `reference_style` (un court extrait). Le code est dans `core/document_long_miniature.py`. Une valeur invalide est refusée avec un message pour le modèle ; une valeur absente ne fait jamais échouer. Ce que le modèle n’a pas fourni est écrit par une planification côté serveur avant le premier chapitre. Un échec de cette planification ne bloque jamais le document. La rédaction de chaque chapitre reçoit ces champs (voir « Ce que reçoit le modèle d’écriture »). Les états enregistrés font partie de l’export des données et sont supprimés avec le compte (`core/document_long_comptes.py`).

| Variable d’environnement | Défaut | Rôle |
|---|---|---|
| `DOCUMENT_LONG_MINIATURE_CHAMP_MAX` | `600` | caractères par champ texte de la miniature d’un chapitre |
| `DOCUMENT_LONG_MINIATURE_POINTS_MAX` | `12` | éléments par liste |
| `DOCUMENT_LONG_MINIATURE_TOTAL_MAX` | `60000` | caractères pour toutes les miniatures réunies |
| `DOCUMENT_LONG_STYLE_CHAMP_MAX` | `600` | caractères par champ de la feuille de style |
| `DOCUMENT_LONG_STYLE_GLOSSAIRE_MAX` | `60` | entrées du glossaire |
| `DOCUMENT_LONG_REFERENCE_MAX` | `4000` | caractères de la référence de style |
| `DOCUMENT_LONG_PLANIFICATION` | `1` | `0` désactive la planification par le serveur |
| `DOCUMENT_LONG_PLANIFICATION_CHAPITRES_PAR_APPEL` | `6` | chapitres planifiés par appel |
| `DOCUMENT_LONG_PLANIFICATION_ESSAIS` | `2` | essais ratés avant de sauter un lot |
| `DOCUMENT_LONG_MODELE_PLANIFICATION` | - | modèle de la planification ; vide : le modèle d’écriture du document |

### Mémoire vivante d’un long document

Après chaque chapitre fini, un appel court à un modèle économique écrit le résumé réel du chapitre, les renvois possibles et les faits nouveaux (noms, chiffres, termes, définitions, choix), puis reporte les écarts sur la miniature des chapitres suivants. La fiche de faits ne perd et ne remplace jamais un fait : une valeur différente est notée dans `contradictions`. Un résumé raté est retenté une fois, puis le document continue. Code : `core/document_long_memoire.py`.

Le modèle se change sans redéploiement : colonne `valeur_texte` de la ligne `document_long_modele_resume` de la table `parametres_outils`, lue à chaque appel. Si elle est vide ou illisible : `DOCUMENT_LONG_MODELE_RESUME`, puis le modèle DeepSeek principal. Les fournisseurs Claude, GPT, Gemini et Grok ignorent le plafond de sortie : le serveur arrête alors de lire à la taille maximale.

| Variable d’environnement | Défaut | Rôle |
|---|---|---|
| `DOCUMENT_LONG_MEMOIRE` | `1` | `0` désactive la mémoire vivante |
| `DOCUMENT_LONG_MODELE_RESUME` | - | modèle de secours des résumés |
| `DOCUMENT_LONG_RESUME_ESSAIS` | `2` | essais par chapitre |
| `DOCUMENT_LONG_RESUME_DELAI_SECONDES` | `120` | délai d’un appel |
| `DOCUMENT_LONG_RESUME_SORTIE_TOKENS` | `4000` | plafond de sortie demandé |
| `DOCUMENT_LONG_RESUME_REPONSE_MAX` | `16000` | caractères lus au plus |
| `DOCUMENT_LONG_RESUME_CARACTERES_MAX` | `900` | caractères d’un résumé |
| `DOCUMENT_LONG_FAIT_CARACTERES_MAX` | `200` | caractères d’un fait |
| `DOCUMENT_LONG_FAITS_PAR_CHAPITRE_MAX` | `40` | faits gardés par chapitre, chiffres et termes d’abord |
| `DOCUMENT_LONG_RESUMES_DETAILLES` | `3` | derniers résumés gardés en entier à la lecture |
| `DOCUMENT_LONG_RESUME_COURT_CARACTERES` | `160` | longueur d’un résumé ancien |
| `DOCUMENT_LONG_RESUMES_TOTAL_MAX` | `6000` | taille visée pour tous les résumés |

### Relecture finale

Une fois le fichier livré, un appel lit les résumés des chapitres et la fiche de faits et liste les contradictions et les répétitions nettes. Seuls les chapitres signalés sont corrigés, un appel chacun : le modèle reçoit le chapitre découpé en blocs numérotés et ne renvoie que les blocs à changer, le reste est gardé à l’identique. Une correction qui raccourcit trop le chapitre ou fait disparaître un chiffre ou un terme de la fiche est refusée et retentée une fois. Si un chapitre a changé, le fichier est refabriqué. Tout échec laisse le document livré tel quel, et les problèmes non corrigés sont signalés à l’IA du chat. La relecture demande la mémoire vivante et au moins deux chapitres résumés. Code : `core/document_long_relecture.py`.

Modèle : le modèle d’écriture du document, sauf si la colonne `valeur_texte` de la ligne `document_long_modele_relecture` de `parametres_outils` (ou sinon `DOCUMENT_LONG_MODELE_RELECTURE`) en désigne un autre.

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `DOCUMENT_LONG_RELECTURE` | `1` | `0` désactive la relecture |
| `DOCUMENT_LONG_RELECTURE_PAGES_MIN` | `1` | nombre de pages visé à partir duquel on relit |
| `DOCUMENT_LONG_RELECTURE_ESSAIS` | `2` | essais par appel |
| `DOCUMENT_LONG_REECRITURES_MAX` | `8` | chapitres corrigés au plus |
| `DOCUMENT_LONG_REECRITURE_PART_MIN` | `70` | part minimale de mots gardés, en pourcentage |

### Ce que reçoit le modèle d’écriture

Quand le document a une mémoire (miniature, feuille de style, fiche de faits ou résumés), la consigne a une partie stable puis une partie propre au chapitre (`core/document_long_consigne.py`). Stable : brief, fichiers, feuille de style, référence de style (à défaut, le début du premier chapitre), plan avec le rôle de chaque chapitre. Propre au chapitre : miniature du chapitre en cours et de ses voisins, fiche de faits, résumés de ce qui est écrit, fin du chapitre précédent. Au-dessus de la taille maximale, les éléments lointains sont raccourcis ; la fiche de faits ne l’est jamais. Un document sans mémoire garde l’ancienne consigne. La partie stable est marquée pour le cache chez Claude ; les autres fournisseurs la mettent en cache d’eux-mêmes.

Une réponse coupée par le fournisseur est détectée : la dernière ligne inachevée est redemandée en entier, puis recollée. Si le fichier final est trop court, seuls les chapitres trop courts sont rouverts. Un chapitre qui a sa longueur prévue n’est jamais rouvert. La structure est garantie par le code (`core/document_long_structure.py`) : sous-sections déjà écrites écartées, pièges, pour aller plus loin et sources réunis une fois à la fin du chapitre, titres en double retirés, numérotation faite à l’assemblage (documents seulement, pas les diapositives). Une sous-section ajoutée après coup est replacée avant les parties de fin, une formule `$$` laissée ouverte est refermée à l’assemblage, et un premier chapitre préliminaire (plan détaillé, préface) n’est pas numéroté.

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `DOCUMENT_LONG_CONSIGNE_MAX` | `60000` | caractères de la consigne, hors fichiers de la personne |
| `DOCUMENT_LONG_VOISINS` | `1` | chapitres voisins détaillés de chaque côté |
| `DOCUMENT_LONG_REFERENCE_AUTO` | `2000` | caractères du premier chapitre pris comme référence de style |
| `DOCUMENT_LONG_SORTIE_MAX` | `32000` | tokens de sortie au plus par réponse |
| `DOCUMENT_LONG_MOTS_PAR_REPONSE` | sortie / 4 | mots demandés au plus par réponse |
| `DOCUMENT_LONG_LIMITES_MODELES` | - | réglage par modèle, en JSON : `{"modele": {"tokens": 4096, "mots": 1000}}` |

Le chat texte avec Claude utilise désormais le même plafond de sortie que la boucle avec outils (64 000 tokens par défaut) au lieu de 4 096.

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
| `rapport` | Word : modèle dessiné (`modeles_documents/rapport.docx`), couverture en aplat de couleur, tableaux à en-tête plein. Choisi seulement sur demande |

`grille`, `revue` et `dossier` (27 décembre 2026) sont composés dans `core/styles_composes_word.py`. Les numéros de partie sont la numérotation automatique de Word, absente si un titre porte déjà son numéro.

- **Word :** `_habiller_langage` et `_habiller_titre_de_garde` dans `core/generation_word_riche.py` écrivent de vrais styles (titres, titre, citation) et une mise en forme directe sur la page de garde : tout reste modifiable dans Word.
- **PDF :** `core/langages_documents.py` (`css`) ajoute des règles CSS après celles d'origine. Le langage classique n'ajoute rien.
- **Choix (27 décembre 2026) :** le modèle précise toujours `langage` pour un nouveau document, sinon l'outil refuse. Rien n'est tiré du titre. Une suite garde le langage gardé dans les propriétés du fichier (Word) ou dans la source stockée (PDF) ; un document fait avant cette fonction reste `classique`.
- **Trois cartes** (`core/cartes_styles.py`) : la carte 1 est un style qui varie, choisi par le modèle. Les cartes 2 et 3 sont imposées : `grille` puis `dossier` en Word, `magazine` puis `moderne` en PDF. `revue` (Word) et `classique` (PDF) font partie des styles qui varient.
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

## Mesure des tokens

Chaque appel qui écrit un long document laisse une ligne `[USAGE]` dans les journaux, avec l'identifiant du document et le numéro du chapitre : tokens d'entrée, lus en cache et générés. `python scripts/mesurer_document_long.py` estime, sans réseau, le volume envoyé au modèle pour 20 à 300 pages.

## Fiabilité des encadrés, formules et sauts de page (1 janvier 2027)

- Dans un encadré, le retrait s'ajoute à celui de la liste : puces et numéros restent dans le fond coloré (`core/mise_en_page_word.py`).
- Une formule vide n'est jamais insérée. Une formule illisible reste en texte, sans `$$`, et le modèle est prévenu. Les numéros `\tag` sont gardés, y compris dans un environnement `aligned`.
- Avant livraison, les structures vides que Word refuse sont retirées puis le fichier est contrôlé (`core/controle_fichier_word.py`).
- Deux colonnes (style `revue` ou exigence `colonnes:2`) : encadrés, listes et formules courtes restent dans les colonnes. Titres principaux, résumé, tableaux, images, codes et longues formules prennent toute la largeur.
- Un saut de page n'est pas répété et n'est pas gardé en fin de document. Un sommaire très long ne liste que les niveaux les plus hauts.

## Long document : contrôles après assemblage

Le rendu des pages est mesuré (aucun modèle ne les regarde). Seuls les blocs en cause, et ceux qui contiennent une phrase interdite, sont réécrits, en une seule passe ; ce qui reste est signalé à la personne. Le long document reçoit aussi les demandes précises, l'en-tête, le filigrane, le PDF en plus et un brouillon modifiable. Réglages : `DOCUMENT_LONG_CONTROLE` (`0` coupe les réécritures), `DOCUMENT_LONG_CONTROLE_CHAPITRES_MAX` (`5`).

Les longues présentations reçoivent aussi notes, graphiques natifs, images, modèle de la personne, transitions et palettes. L'IA du chat transmet ce que le rédacteur ne voit pas par `matiere` et `images`.
