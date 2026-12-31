# Génération de classeurs Excel

[English version](GENERATION_EXCEL.md) · **Version française**

L'outil `generer_document_excel` produit un fichier `.xlsx` à partir de noms de colonnes et de lignes. Le code vit dans `core/generation_excel_riche.py` (construction du classeur, sans stockage ni réseau), `core/generation_excel_avance.py` (couleurs qui suivent les valeurs, listes déroulantes, vrais tableaux Excel), `core/generation_documents.py` (stockage, aperçu PDF, relecture d'un classeur précédent) et `core/outils_generation_documents.py` (outil MCP et texte de description donné au modèle).

## Ce que contient le classeur

- Plusieurs feuilles (`feuilles`, 20 au plus), ou une feuille à partir de `en_tetes` et `lignes`. Les noms de feuilles sont nettoyés (Excel interdit `\ / ? * [ ] :`) et rendus uniques.
- Couleurs et police choisies par l'IA pour chaque classeur, aucun thème imposé. `couleurs` est obligatoire dans l'outil : `{"principale", "accent", "texte"}`. Le texte des en-têtes et des cellules est ajusté pour rester lisible. Sans couleur, une teinte est tirée du titre. Les séries des graphiques reprennent la même palette.
- Formats de colonnes (`formats`, une liste ou `{colonne: format}`) : `texte`, `entier`, `decimal`, `montant`, `pourcentage`, `date`, `heure`, `date_heure`. Dans une colonne qui a un format de nombre ou de date, les textes comme `12,5`, `15%`, `1 200,50 €` ou `13/12/2026` deviennent de vrais nombres et de vraies dates. Une colonne sans format garde ses textes tels quels (un identifiant comme `007` n'est jamais changé en nombre).
- Formules vivantes : une valeur qui commence par `=`. L'IA peut écrire des noms de fonctions français (`SOMME`, `SI`) et le séparateur `;` : ils sont convertis en noms anglais et en virgules, comme le format de fichier l'exige.
- Graphiques (`graphiques`) : `colonnes`, `barres`, `ligne`, `camembert`, `nuage` (nuage de points) ou `aire`, avec `categories` et `valeurs` désignées par nom ou numéro de colonne. Ils sont placés sous les données (à droite au delà de 40 lignes). Un nuage de points demande des nombres dans `categories` (l'axe horizontal) et ne trace que des points. Plusieurs séries d'aires sont empilées sauf si `empile` vaut `false`. Les écritures `nuage_de_points`, `scatter` et `area` sont acceptées.
- Mise en page automatique : en-tête coloré et figé, filtres, lignes alternées, largeurs de colonnes adaptées au contenu, impression ajustée à la largeur d'une page (paysage dès 7 colonnes, en-tête répété).

Tous les réglages visuels sont dans `PARAMETRES` de `core/generation_excel_riche.py` et de `core/generation_excel_avance.py`.

## Couleurs qui suivent les valeurs, listes déroulantes et vrais tableaux (19 décembre 2026)

Trois clés se placent dans chaque objet de `feuilles`, ou en paramètres de l'outil pour la feuille unique donnée par `en_tetes` et `lignes`. Le code est dans `core/generation_excel_avance.py`. Rien ici ne retire ni ne change une option existante.

**`mise_en_forme_conditionnelle`** : une liste de règles qui colorent les cellules d'après leurs valeurs ; la couleur suit quand une valeur change (une couleur peinte à la main ne le fait pas).

| `regle` | Demande | Résultat |
|---|---|---|
| `superieur`, `superieur_ou_egal`, `inferieur`, `inferieur_ou_egal` | `colonne`, `valeur` | cellules comparées à un nombre, à une cellule comme `$H$1` ou à une formule |
| `egal`, `different` | `colonne`, `valeur` | pareil, et un texte est accepté |
| `entre` | `colonne`, `valeur`, `valeur2` | cellules comprises entre les deux valeurs |
| `texte_contient` | `colonne`, `valeur` | cellules qui contiennent le texte |
| `doublons`, `vide` | `colonne` | valeurs répétées, cellules vides |
| `formule` | `formule` | formule libre écrite pour la première ligne de données (`=$D2>$C2`) ; sans `colonne`, elle couvre tout le tableau |
| `echelle_couleurs` | `colonne` | dégradé de couleurs ; `couleurs` donne 2 ou 3 couleurs, du plus petit au plus grand (rouge, jaune, vert par défaut) |
| `barres` | `colonne` | barres de données |

Options : `couleur` (`vert`, `rouge`, `jaune`, `orange`, `bleu`, `gris`, ou un code hexadécimal ; sans couleur, l'accent du classeur éclairci, toujours lisible), `ligne_entiere` (colore toute la ligne d'après la valeur de la colonne ; pas pour `echelle_couleurs`, `barres`, `doublons`), `gras`. Les symboles (`>`, `<=`, `=`...) sont acceptés comme `regle`. Les règles couvrent les lignes de données. 20 règles au plus par feuille. Une comparaison à une cellule est toujours rendue absolue (`h1` devient `$H$1`) ; pour comparer à une autre colonne de la même ligne, utiliser `formule`.

**`listes_deroulantes`** : une liste de `{colonne, valeurs}` (les choix) ou `{colonne, plage}` (cellules comme `Parametres!$A$2:$A$10`). La cellule propose un menu et refuse les autres valeurs (`autoriser_autre=true` avertit seulement). La liste couvre aussi les 500 lignes sous les données, donc les lignes ajoutées sont protégées, sauf quand une ligne de totaux suit les données. `message_aide`, `titre_aide`, `message_erreur` et `titre_erreur` viennent du modèle, dans la langue du classeur ; sans eux, Excel affiche ses propres messages, dans la langue de la personne. Une liste écrite dans la cellule est limitée à 255 caractères par Excel : une liste plus longue, ou un choix qui contient une virgule ou un guillemet, va dans une feuille cachée nommée `_listes`, placée à la fin du classeur. Si des données de la colonne ne font pas partie des choix, un avertissement le dit. Une `plage` est contrôlée strictement (pas d'autre classeur, pas d'appel de programme).

**`tableau`** : `true` déclare les données comme un vrai tableau Excel (nom `Tbl<numéro de feuille>_<nom de feuille>`, style `TableStyleLight1`, filtres dans l'en-tête, lignes qui s'agrandissent seules avec leurs formules et leurs couleurs). Les couleurs d'en-tête du classeur sont gardées ; les lignes alternées viennent du style du tableau au lieu de fonds de cellules, et le filtre habituel est remplacé par celui du tableau. Un tableau demande des en-têtes remplis, tous différents et qui ne commencent pas par `=`, au moins une ligne de données, et aucune cellule libre (`cellules`) dans la zone des données : sinon il est ignoré avec un avertissement et la feuille garde son filtre habituel. Avec `totaux`, la ligne de totaux est séparée du tableau par une ligne vide, pour que le tableau puisse s'agrandir dans cet espace. Un tableau ne s'agrandit pas tant que la feuille est protégée (`protection`) : la combinaison est permise mais renvoie un avertissement.

Suite en plusieurs appels : une règle ou une liste redemandée n'est pas dupliquée, `tableau` reste actif une fois demandé. Tous les avertissements (type de règle inconnu, colonne manquante, couleur invalide, formule refusée) sont renvoyés en lignes `Attention` ; une règle qui échoue est ignorée et ne fait jamais échouer le classeur.

## Contrôle visuel

Avec le fichier final, le serveur convertit le classeur en PDF (LibreOffice, la même conversion que Word et PowerPoint) et ajoute un avertissement quand des cellules affichent `###` au lieu de leur valeur (colonne trop étroite pour un nombre ou une date) ou quand du contenu touche le bord de la page imprimée. Voir [Contrôle visuel et plusieurs versions](GENERATION_CONTROLE_ET_VERSIONS.fr.md). Le recalcul des formules est un autre contrôle, décrit plus bas.

## Ce qui est corrigé ou refusé

Chaque correction est listée dans la réponse de l'outil sur une ligne `Attention : ...`, pour que l'IA la vérifie ou la signale à l'utilisateur.

| Cas | Comportement |
|---|---|
| Caractères de contrôle invisibles dans un texte | Retirés (sinon Excel refuse tout le fichier) |
| Texte de plus de 32767 caractères | Coupé |
| Liste ou objet dans une cellule | Écrit en texte |
| Lignes plus courtes ou plus longues que l'en-tête | Complétées par des cellules vides, ou coupées |
| `NaN` ou nombre infini | Laissé vide |
| Formule dangereuse (`HYPERLINK`, `WEBSERVICE`, `CALL`, `IMPORTXML`..., classeur externe, appel de programme `cmd\|...`) | Gardée en texte simple, jamais exécutée |
| Formule aux parenthèses ou guillemets mal fermés, ou de plus de 8000 caractères | Gardée en texte simple (Excel proposerait sinon de réparer le fichier) |
| Format, colonne ou type de graphique inconnu | Ignoré ou remplacé, avec un avertissement |
| Plus de 300000 cellules, plus de 20 feuilles | Refusé avec un message clair |

Un texte qui commence par `+`, `-` ou `@` n'est jamais traité comme une formule.

## Gros classeurs

Les données qu'une règle ou un calcul produit (des milliers de lignes fictives, une série, une table calculée) ne se tapent jamais dans des appels d'outil : l'IA reçoit la consigne (description de l'outil et compétence Excel, 17/12/2026) d'écrire un petit programme openpyxl dans le bac à sable qui génère les lignes et écrit les totaux en vraies formules. Le fichier passe ensuite par le recalcul décrit plus bas (`completer_resultats`) quand son lien est publié.

Données saisies :

Un seul appel est limité par la longueur de la réponse du modèle : beaucoup de lignes s'écrivent donc en plusieurs appels.

1. Premier appel : titre, couleurs, formats, graphiques et premières lignes, avec `suite_a_venir=true`. Les données sont gardées dans le stockage à côté du fichier (`documents/<identifiant>_classeur.json`), aucun aperçu PDF n'est converti et rien n'est ajouté à la bibliothèque.
2. Appels suivants : `suite_du_classeur` reçoit le lien renvoyé par l'appel précédent, et seulement les nouvelles lignes sont données. Avec `en_tetes` et `lignes`, elles vont dans la feuille unique ; avec `feuilles`, dans la feuille de même nom, ou dans une nouvelle feuille. Le titre, les couleurs, la police, les formats et les graphiques du début sont gardés.
3. Dernier appel : `suite_a_venir=false`. Il livre le classeur final et son aperçu, et l'enregistre dans la bibliothèque.

Le classeur entier est reconstruit à chaque appel depuis les données gardées, parce que la bibliothèque qui écrit les fichiers (`openpyxl`) perd les graphiques quand elle rouvre un fichier. Les graphiques couvrent donc toujours toutes les lignes. Pour `suite_du_classeur`, seuls les liens de nos propres fichiers générés sont acceptés.

## Totaux, cellules d'hypothèses et recalcul

Dans chaque objet de feuille, l'IA peut aussi donner :

- `totaux` : `{"Montant": "somme"}` (aussi `moyenne`, `min`, `max`, `nombre`) ajoute une ligne de totaux en formules vivantes, avec `libelle_total` comme mot, dans la langue du classeur.
- `cellules` et `formats_cellules` : cellules libres comme `{"G1": "Taux", "H1": 0.18}` à droite du tableau, pour les hypothèses utilisées dans les formules (`$H$1`).
- Formats Excel personnalisés (par exemple `#,##0 "FCFA"`) en plus des formats nommés, et dates ISO (`2026-12-13`) converties en vraies dates quand la colonne n'a pas de format.
- Alias de graphiques : `series` pour `valeurs`, `titre_x` et `titre_y` pour les titres d'axes.

Avant la livraison, le classeur est recalculé avec LibreOffice (`core/recalcul_excel.py`). Les erreurs de formule reviennent en lignes `Attention` pour que l'IA les corrige et rappelle l'outil, et les valeurs calculées reviennent en `Valeurs calculées`. Les parties intermédiaires d'un classeur long ne sont pas recalculées. Voir aussi [Génération Excel et LaTeX](GENERATION_EXCEL_LATEX.fr.md).

## Noms définis, commentaires et protection de feuille (20 décembre 2026)

Trois clés de plus se mettent dans chaque objet de feuille, à côté de `totaux` et `cellules` :

- `noms` : `{"TauxTVA": "H1"}` donne un nom du classeur à une cellule, à une plage (`"B2:B9"`) ou à toutes les lignes de données d'une colonne (donne son en-tête ; la ligne de totaux est exclue). Les formules s'écrivent alors `=B2*TauxTVA` ou `=SUM(Ventes)`. Un nom n'a pas d'espace et ne ressemble ni à une adresse de cellule (`A1`, `TVA2026`) ni à une référence R1C1 ; il est unique dans le classeur quelle que soit la casse, le premier est gardé. Une adresse de cellule l'emporte sur un en-tête de colonne qui s'écrit pareil.
- `commentaires` : `{"B1": "Hors taxes"}` accroche une note à une cellule (1000 caractères au plus, 100 notes par feuille).
- `protection` : `true` verrouille toute la feuille, ou `{"cellules_modifiables": ["H1", "B2:B9"], "colonnes_modifiables": ["Statut"]}` laisse ces cellules libres. Il n'y a pas de mot de passe : la protection évite une fausse manipulation, elle ne cache rien. Le filtre, le tri et la largeur des colonnes restent permis. Les cellules d'hypothèses (`cellules`) sont verrouillées comme les autres : il faut les citer dans `cellules_modifiables`.

Dans un classeur construit en plusieurs appels, les noms et les commentaires sont fusionnés, les cellules libres s'additionnent, et une feuille protégée le reste.

## Contrôle de cohérence du classeur (31 décembre 2026)

Une formule peut être fausse sans afficher d'erreur. `core/coherence_excel.py` lit le classeur terminé, sans appel à un modèle, et signale au modèle : un total qui oublie des lignes à côté de sa plage, une formule construite autrement que celles du dessus et du dessous, une référence à une cellule vide au milieu des données, et un total tapé à la main. Ce sont des indices, pas des certitudes : le modèle vérifie. Il ne tourne que dans `generer_excel`, pas sur les fichiers faits par l'exécution de code. Le réglage `DOCUMENTS_COHERENCE_EXCEL=0` le coupe.

## Tests

`tests/test_generation_excel_riche.py` couvre les couleurs, les formats, les valeurs invalides, les formules, les graphiques (dont nuage de points et aires), les noms définis, les commentaires, la protection, la suite et l'outil MCP, sans réseau (faux stockage). `tests/test_generation_excel_avance.py` couvre les règles de couleur, les listes déroulantes, les tableaux, leur suite en plusieurs appels et le contrôle visuel d'Excel (avec un vrai rendu quand LibreOffice est installé).

## Résultats des formules dans les fichiers de l'exécuteur de code (15 décembre 2026)

L'exécuteur de code (openpyxl, pandas) écrit les formules sans leurs résultats : le lecteur de Classinus affichait des cases vides (Moyenne, Rang, Mention) et des graphiques sans valeurs. Avant qu'un fichier `.xlsx` de l'exécuteur de code reçoive son lien (`download_files`, fichier seul ou ZIP), `core/recalcul_excel.py` (`completer_resultats`) le recalcule avec LibreOffice et enregistre les résultats à côté des formules. Le lien pointe donc toujours vers un fichier complet, y compris quand il est téléchargé et ouvert dans Excel. Cela prend environ une seconde et ne retarde jamais la réponse du chat : le recalcul se fait dans l'appel d'outil qui publie le fichier. Si LibreOffice est absent, si le fichier est trop gros (5 Mo), si le recalcul échoue ou ferait perdre des formules, le fichier d'origine est publié tel quel.
