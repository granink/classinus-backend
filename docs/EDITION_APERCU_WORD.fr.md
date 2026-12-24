# Modifier un passage depuis l'aperçu Word, Excel ou PowerPoint

[English version](EDITION_APERCU_WORD.md) · **Version française**

Depuis l'aperçu d'un document Word, d'un classeur Excel ou d'une présentation PowerPoint créés par Classinus, la personne sélectionne un passage (ou des cellules, pour Excel) et demande de le réécrire (plus court, plus simple, plus formel), écrit elle-même ce qu'elle veut changer (consigne libre) ou le corrige à la main. Le code vit dans `core/reecriture_passage.py` (Word et PowerPoint), `core/reecriture_cellules.py` (Excel) et `api/documents_apercu.py` (routes). Le côté écran est décrit dans `docs/LECTEURS_PROPRES.fr.md` du dépôt frontend.

## Le modèle est celui de la personne

La réécriture est faite par le modèle que la personne a choisi dans le sélecteur de Classinus, avec l'effort qu'elle a réglé, exactement comme pour un message du chat. Le code n'impose jamais un modèle. Le frontend envoie `modele` et `effort` ; `effort_valide_pour_modele` ramène l'effort à une valeur permise par ce modèle. Un identifiant de modèle absent ou inconnu est ignoré et retombe sur le repli de `core/document_long.py:ecrire_texte`, comme dans le chat : ce n'est jamais une erreur pour la personne.

## Deux routes, deux gestes

| Route | Ce qu'elle fait | Enregistre quelque chose ? |
|---|---|---|
| `POST /api/documents/reecrire-passage` | Le modèle propose un texte pour `texte` selon `action` (`plus_court`, `plus_simple`, `plus_formel`, ou `libre` avec le champ `consigne`). | Non |
| `POST /api/documents/remplacer-passage` | Remplace `avant` par `apres` dans le document `url` et enregistre une nouvelle copie. | Oui, une nouvelle copie |

Les deux demandent un compte connecté (401 typé sinon) et sont limitées en débit (30 et 20 par minute).

## Consigne libre

Avec `action` égale à `libre`, la personne écrit elle-même ce qu'elle veut changer (par exemple « ajoute un exemple chiffré » ou « reformule pour des élèves de collège »). Le champ `consigne` contient son texte. Le modèle reçoit la demande et le passage, applique exactement la demande, et répond avec le passage modifié en un seul paragraphe. Les blancs de la consigne sont nettoyés. Pour les trois actions prédéfinies, `consigne` est ignoré.

| Situation | Code d'erreur | Statut |
|---|---|---|
| `libre` sans consigne (vide ou seulement des blancs) | `REECRITURE_CONSIGNE_VIDE` | 400 |
| Consigne plus longue que la limite | `REECRITURE_CONSIGNE_TROP_LONGUE` | 413 |

## Une copie, jamais un écrasement

Le remplacement ne touche jamais l'ancien fichier. Il crée un nouveau document (`documents/<id>.docx`, aperçu PDF compris, sommaire recalculé) et le range dans la bibliothèque de la personne avec l'origine `ia_generee`. L'ancien lien, dans le chat comme dans la bibliothèque, ouvre toujours l'ancienne version : la personne peut revenir en arrière. Le nom de la copie vient du titre du document.

Seuls les documents Word, Excel et PowerPoint créés par Classinus (stockés dans `documents/`) sont modifiables : c'est `charger_document_word_precedent` (Word), `charger_presentation_precedente` (PowerPoint) ou `_charger_classeur_modifiable` (Excel) qui le vérifie, comme pour la relecture d'un document par le chat. Le type est choisi d'après l'extension de l'adresse (`.docx`, `.pptx`, `.xlsx`).

## Comment le passage est retrouvé dans le fichier

Le texte sélectionné dans l'aperçu n'a pas toujours les mêmes blancs que le fichier (espaces insécables, retours à la ligne, doubles espaces). La recherche ignore ces différences. Elle porte sur les paragraphes du corps du document, tableaux compris, et sur le texte ordinaire (`w:t`).

Le remplacement ne devine jamais :

| Situation | Code d'erreur | Statut |
|---|---|---|
| Passage absent, ou à cheval sur deux paragraphes | `REECRITURE_PASSAGE_INTROUVABLE` | 422 |
| Passage présent plusieurs fois | `REECRITURE_PASSAGE_AMBIGU` | 409 |
| Le paragraphe contient une formule (elle serait perdue) | `REECRITURE_PASSAGE_AVEC_FORMULE` | 422 |
| Document qui n'est pas un Word créé par Classinus | `REECRITURE_DOCUMENT_NON_MODIFIABLE` | 422 |
| Nouveau texte vide | `REECRITURE_TEXTE_VIDE` | 400 |

La mise en forme est gardée : le nouveau texte prend le style du premier morceau de texte touché, les autres morceaux touchés perdent seulement la partie remplacée.

## Présentations PowerPoint (19 décembre 2026)

Même geste que pour Word, sur les diapositives (`remplacer_passage_pptx`). La recherche porte sur tous les paragraphes (`a:p`) de toutes les diapositives : titres, zones de texte, formes, groupes, cases de tableau. Un retour à la ligne dans un paragraphe (`a:br`) compte pour un espace. Le passage doit tenir dans un seul paragraphe d'une diapositive et être unique dans toute la présentation, sinon `REECRITURE_PASSAGE_INTROUVABLE` ou `REECRITURE_PASSAGE_AMBIGU`, comme pour Word. Le nouveau texte prend le style du premier morceau touché. Les formules d'une présentation sont des images : jamais du texte sélectionnable, donc pas de contrôle de formule. La copie est enregistrée en `documents/<id>.pptx` avec son aperçu, sous le titre de la présentation (sinon le titre de la première diapositive, sinon `presentation`).

## Classeurs Excel (19 décembre 2026)

Dans un classeur, on ne cherche pas un texte : on désigne des cellules. Deux routes de plus, même principe (le modèle propose, la personne accepte, une copie est enregistrée), logique dans `core/reecriture_cellules.py`.

| Route | Ce qu'elle fait | Enregistre quelque chose ? |
|---|---|---|
| `POST /api/documents/reecrire-cellules` | Le modèle réécrit chaque texte de `textes` selon `action` (mêmes actions et même consigne libre que pour un passage). Réponse : `textes`, dans le même ordre. | Non |
| `POST /api/documents/remplacer-cellules` | Remplace, dans la feuille `feuille` du classeur `url`, chaque cellule de `cellules` (`cellule` : « B3 », `avant`, `apres`) et enregistre une nouvelle copie. | Oui, une nouvelle copie `documents/<id>.xlsx` |

**Une cellule est adressée par sa feuille et sa coordonnée**, jamais par son texte : il n'y a donc pas de cas « passage ambigu » (le même mot « Total » dans dix cellules). `avant` sert seulement à vérifier que le fichier est bien celui que la personne regarde : pour une cellule de texte il doit être égal au texte du fichier (blancs ignorés), pour un nombre il est ignoré.

**Le fichier n'est jamais réenregistré par openpyxl**, qui perdrait les graphiques et d'autres éléments. openpyxl ne sert qu'à lire et contrôler. Le remplacement se fait dans le XML de la feuille : seule la cellule touchée change (son style est gardé), toutes les autres parties du fichier sont recopiées telles quelles, dans le même ordre. Un texte est écrit en chaîne en ligne (`inlineStr`), un nombre en valeur numérique.

| Situation | Code d'erreur | Statut |
|---|---|---|
| Feuille absente du classeur | `REECRITURE_FEUILLE_INTROUVABLE` | 422 |
| Coordonnée invalide ou donnée deux fois | `REECRITURE_CELLULE_INVALIDE` | 400 |
| Cellule vide | `REECRITURE_CELLULE_VIDE` | 422 |
| Cellule à formule (elle serait perdue) | `REECRITURE_CELLULE_AVEC_FORMULE` | 422 |
| Cellule couverte par une fusion (seule la première, en haut à gauche, se modifie) | `REECRITURE_CELLULE_FUSIONNEE` | 422 |
| Date, case à cocher ou erreur | `REECRITURE_CELLULE_NON_MODIFIABLE` | 422 |
| Nombre illisible dans une cellule de nombre | `REECRITURE_CELLULE_NOMBRE_ATTENDU` | 422 |
| Texte vu différent du texte du fichier | `REECRITURE_PASSAGE_INTROUVABLE` | 422 |
| Trop de cellules à la fois | `REECRITURE_CELLULES_TROP_NOMBREUSES` | 413 |

**Un nombre écrit à la main** (`lire_nombre`) accepte « 12,5 », « 1 234,50 € », « 1.234,50 » ou « 1,234.50 ». Un seul séparateur est la virgule décimale, plusieurs du même signe sont des milliers (par groupes de trois chiffres), et quand les deux apparaissent le dernier est décimal. Comme dans Excel, dans une cellule au format pourcentage, 12 ou 12 % valent 0,12.

**Les formules suivent.** Les formules restent intactes. Si le classeur en a, `fullCalcOnLoad` est posé pour qu'Excel recalcule tout à l'ouverture. Les résultats déjà enregistrés dans le fichier (ceux que lit l'aperçu de Classinus) sont recalculés par LibreOffice (même exécution isolée que `core/recalcul_excel.py`, sur une copie sans résultats pour l'obliger à calculer) puis réécrits dans les cellules à formule. Sans LibreOffice, le fichier reste valide et seuls ces résultats gardent leur ancienne valeur jusqu'à l'ouverture dans Excel. Les valeurs mises en cache à l'intérieur des graphiques sont aussi rafraîchies par Excel à l'ouverture.

## Éléments : images, tableaux, formes, paragraphes (19 décembre 2026)

Le code vit dans `core/elements_document.py`. Deux routes de plus, chacune enregistre une **nouvelle copie** (même règles que pour un passage : l'ancien fichier reste intact, copie rangée dans la bibliothèque, aperçu compris) :

| Route | Ce qu'elle fait |
|---|---|
| `POST /api/documents/supprimer-element` | Retire l'élément désigné par `repere` dans le document `url` (Word ou PowerPoint). |
| `POST /api/documents/transformer-element` | Déplace et redimensionne l'élément d'une diapositive selon `boite` (fractions de la diapositive). PowerPoint seulement : sur Word, `ELEMENT_ACTION_NON_PRISE_EN_CHARGE` (422). |

Les deux demandent un compte connecté et sont limitées à 20 par minute.

Le `repere` dit quel élément, sans jamais deviner :

| `type` | Champs | Comment le serveur le retrouve |
|---|---|---|
| `diapositive` | `diapositive` (à partir de 1), `index`, `boite` (x, y, l, h) | Compare `boite` à la position réelle de chaque forme de la diapositive, avec 2 % de tolérance. Si deux formes occupent la même place, `index` (rang mesuré dans l'aperçu) tranche, sinon `ELEMENT_AMBIGU` (409). Aucune forme proche : `ELEMENT_INTROUVABLE` (422). |
| `image` | `numero`, `total` | N-ième image du corps du document. Le fichier doit en compter exactement `total`, sinon `ELEMENT_INTROUVABLE`. |
| `tableau` | `numero`, `total` | N-ième tableau qui n'est pas dans un autre tableau, même règle sur `total`. |
| `paragraphe` | `texte` | Paragraphe hors tableau dont le texte (blancs ignorés) est identique. Absent : `ELEMENT_INTROUVABLE`. Plusieurs : `ELEMENT_AMBIGU`. |

Ce qui est fait au fichier :

- **Supprimer, PowerPoint** : la forme est retirée, et le fichier d'une image n'est gardé que si une autre forme de la diapositive le cite encore.
- **Supprimer, Word** : une image est retirée avec son paragraphe s'il ne contenait qu'elle (pas de ligne vide laissée) ; une cellule de tableau garde toujours un paragraphe ; un paragraphe qui porte un saut de section n'est pas supprimé. Le sommaire est recalculé.
- **Déplacer et agrandir** : la boîte voulue doit garder l'élément visible et assez grand (`ELEMENT_BOITE_INVALIDE`, 400). Un titre qui hérite sa place du modèle reçoit sa propre position. Un tableau voit ses colonnes et ses lignes mises à l'échelle.

Autres codes : `ELEMENT_REPERE_INVALIDE` (400, repère absent ou incohérent), plus les codes `REECRITURE_DOCUMENT_*` déjà décrits. Tous les codes `ELEMENT_*` sont dans `core/erreurs.py` (français et anglais) et dans `lib/erreurs.ts` du frontend.

Tests : `tests/test_elements_document.py`.

## Réglage

`CLASSINUS_REECRITURE_PASSAGE_MAX_CARACTERES` (défaut 4000) fixe la taille maximale d'un passage. Au delà : `REECRITURE_PASSAGE_TROP_LONG` (413).

`CLASSINUS_REECRITURE_CONSIGNE_MAX_CARACTERES` (défaut 1000) fixe la taille maximale de la consigne libre. Au delà : `REECRITURE_CONSIGNE_TROP_LONGUE` (413).

`CLASSINUS_REECRITURE_CELLULES_MAX` (défaut 12) fixe le nombre maximal de cellules modifiées en une fois (chaque cellule réécrite est un appel au modèle). Au delà : `REECRITURE_CELLULES_TROP_NOMBREUSES` (413).

## Codes d'erreur

Tous les codes `REECRITURE_*` sont dans `core/erreurs.py` (français et anglais) et dans `lib/erreurs.ts` du frontend. Les deux côtés doivent rester synchronisés.

## Tests

`tests/test_reecriture_passage.py` (remplacement, mise en forme, erreurs typées, modèle de la personne), `tests/test_reecriture_cellules.py` (classeurs Excel : graphiques gardés, nombres, formules, erreurs, copie enregistrée) et `tests/test_api_documents_apercu.py` (routes, connexion requise).
