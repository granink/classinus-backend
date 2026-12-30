# Numéros d'équation, en-tête, PDF avec le Word et conformité à la demande

[English version](GENERATION_CONFORMITE.md) · **Version française**

Quatre ajouts de l'outil `generer_document_word`, faits le 19 décembre 2026 après un cas réel : une personne avait demandé un traité « type revue, deux colonnes, Word et PDF », et le fichier livré n'avait ni colonnes, ni PDF, ni numéros d'équation à droite. Le code vit dans `core/generation_word_riche.py` (construction du fichier), `core/conformite_documents.py` (vérification), `core/generation_documents.py` (PDF et branchement) et `core/outils_generation_documents.py` (paramètres et description donnés au modèle).

## Numéro d'équation à droite

Une formule affichée qui se termine par `\tag{1.4}` est écrite avec son numéro collé au bord droit, entre parenthèses (`\tag*{1.4}` : sans parenthèses). La formule reste une vraie équation Word, centrée dans sa case.

La mise en page est un tableau sans trait d'une ligne et de deux cases : la formule, puis le numéro. Choix voulu : une équation Word d'un paragraphe ne peut pas porter un numéro à droite d'une façon que LibreOffice (utilisé pour le contrôle et l'aperçu) comprenne, alors qu'un tableau se rend de la même façon partout. La largeur du tableau suit l'endroit où l'on écrit : la page entière, ou une colonne quand des colonnes sont ouvertes. Deux formules numérotées qui se suivent sont séparées par un paragraphe minuscule, sinon Word fusionnerait les deux tableaux. Dans un encadré (`:::theoreme`), le fond de l'encadré est repris sur les deux cases.

## En-tête courant

`en_tete` écrit une ligne discrète (italique, petite taille, trait fin dessous) en haut de chaque page. Avec une page de garde, celle-ci n'a pas d'en-tête mais garde son numéro de page. Le texte est gardé dans les propriétés du fichier pour qu'un document écrit en plusieurs appels le conserve. Les sauts de section ajoutés pour les colonnes retirent la « première page différente », qui ne vaut que pour la première section.

## PDF livré avec le Word

`formats=["docx", "pdf"]`, au dernier appel, ajoute à la réponse une ligne `Version PDF (même mise en page) : <lien>` et range le PDF dans la bibliothèque, à côté du Word. Le PDF est fait **à partir du même fichier Word**, donc avec les mêmes colonnes, équations et en-tête : l'aperçu PDF déjà fabriqué pour le chat quand il existe, sinon une conversion locale (`core/pagination_word.py`). Si aucun PDF ne peut être fait, une ligne `Attention` le dit au modèle, qui l'annonce à la personne.

## Vérification de conformité à la demande

Le modèle recopie dans `exigences` ce que la personne a explicitement demandé, au premier appel :

| Forme | Vérifié sur le fichier |
|---|---|
| `colonnes:2` (ou 3) | au moins la moitié du texte se trouve dans des sections à 2 colonnes ou plus |
| `pdf` | un PDF a été fabriqué dans l'appel |
| `sommaire` | le fichier contient un sommaire |
| `page_de_garde` | un titre suivi d'un saut de page en début de fichier |
| `paysage` | la première section est en paysage |
| `en_tete` | un en-tête non vide existe |
| `equations_numerotees` | au moins une formule a son numéro à droite |
| `interdit:<phrase>` | la phrase n'apparaît nulle part dans le texte (comparaison sans accent, sans majuscule ni ponctuation, en mots entiers) |

Une demande d'une autre forme (« démonstrations complètes », « pas de sommaire ») peut y figurer en toutes lettres : le serveur la rappelle au modèle à la fin sans pouvoir la vérifier.

Après la fabrication du fichier fini (dernier appel d'un document en plusieurs appels), le serveur lit le fichier et compare. Chaque écart devient une ligne `Attention : La vérification de conformité à la demande signale : Demandé : ... Constaté : ... Corrige : ...` dans la réponse de l'outil. Le modèle corrige et rappelle l'outil une fois ; si l'écart reste, il livre et le dit.

Pas d'appel à un modèle : c'est du comptage sur le fichier, rapide, gratuit, identique d'un essai à l'autre. Les exigences données au premier appel sont gardées dans les propriétés du fichier et s'ajoutent à celles du dernier appel. Une lecture impossible ne fait jamais échouer la génération (liste d'écarts vide).

Réglage : la variable d'environnement `DOCUMENTS_CONFORMITE` à `0` coupe la vérification (lue à chaque appel, comme `DOCUMENTS_CONTROLE_VISUEL`).

## PowerPoint, Excel et PDF

Depuis le 30 décembre 2026, `generer_document_powerpoint`, `generer_document_excel` et `generer_document` prennent aussi `exigences` (`core/conformite_formats.py`), vérifiées sur le fichier fini du dernier appel :

| Outil | Formes |
|---|---|
| PowerPoint | `diapositives:N` (N, ou jusqu'à 2 de plus pour la couverture et le sommaire), `graphique[:N]`, `tableau`, `images`, `notes`, `interdit:<phrase>` |
| Excel | `feuilles:N`, `feuille:<nom>`, `colonne:<en-tête>`, `totaux`, `graphique[:N]`, `liste_deroulante`, `interdit:<phrase>` |
| PDF | `pages:N` (10 % de tolérance, au moins 1 page), `sommaire`, `paysage`, `interdit:<phrase>` |

Contrairement à Word, ces exigences ne sont pas gardées dans le fichier : le modèle les donne au dernier appel. Les documents fabriqués à la main dans l'espace de code ne sont pas vérifiés.

## Limites connues

- L'outil PDF `generer_document` convertit aussi `\tag` : formule centrée, numéro à droite (20/12/2026).
- Le serveur ne voit pas le message de la personne : il vérifie seulement ce que le modèle a recopié dans `exigences`. Une exigence oubliée n'est pas contrôlée.
- La profondeur du contenu (démonstrations complètes, exactitude) dépend du modèle ; le serveur ne peut que repérer les phrases interdites.

## Tests

`tests/test_conformite_documents.py` (lecture des exigences, vérification, PDF, outil MCP) et `tests/test_generation_word_riche.py`, classe `TestNumeroDEquationEtEnTete` (numéro d'équation, en-tête, mémorisation).

## Texte écrit par le modèle

`core/texte_genere.py` retire les caractères de contrôle avant la fabrication d’un fichier Word et rétablit les commandes LaTeX mal échappées comme `\frac`. Un graphique PowerPoint dont les libellés sont en chinois, japonais ou coréen, alors que rien d’autre dans la présentation ne l’est, est refusé pour que le modèle les réécrive.
