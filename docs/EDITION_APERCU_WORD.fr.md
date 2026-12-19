# Modifier un passage depuis l'aperçu Word ou PowerPoint

[English version](EDITION_APERCU_WORD.md) · **Version française**

Depuis l'aperçu d'un document Word ou d'une présentation PowerPoint créés par Classinus, la personne sélectionne un passage et demande de le réécrire (plus court, plus simple, plus formel), écrit elle-même ce qu'elle veut changer (consigne libre) ou le corrige à la main. Le code vit dans `core/reecriture_passage.py` (logique) et `api/documents_apercu.py` (routes). Le côté écran est décrit dans `docs/LECTEURS_PROPRES.fr.md` du dépôt frontend.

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

Seuls les documents Word et PowerPoint créés par Classinus (stockés dans `documents/`) sont modifiables : c'est `charger_document_word_precedent` (Word) ou `charger_presentation_precedente` (PowerPoint) qui le vérifie, comme pour la relecture d'un document par le chat. Le type est choisi d'après l'extension de l'adresse (`.docx` ou `.pptx`).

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

## Réglage

`CLASSINUS_REECRITURE_PASSAGE_MAX_CARACTERES` (défaut 4000) fixe la taille maximale d'un passage. Au delà : `REECRITURE_PASSAGE_TROP_LONG` (413).

`CLASSINUS_REECRITURE_CONSIGNE_MAX_CARACTERES` (défaut 1000) fixe la taille maximale de la consigne libre. Au delà : `REECRITURE_CONSIGNE_TROP_LONGUE` (413).

## Codes d'erreur

Tous les codes `REECRITURE_*` sont dans `core/erreurs.py` (français et anglais) et dans `lib/erreurs.ts` du frontend. Les deux côtés doivent rester synchronisés.

## Tests

`tests/test_reecriture_passage.py` (remplacement, mise en forme, erreurs typées, modèle de la personne) et `tests/test_api_documents_apercu.py` (routes, connexion requise).
