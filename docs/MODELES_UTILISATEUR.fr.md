> [English version](./MODELES_UTILISATEUR.md) · **Version française**

# Mes modèles (modèles Word, PowerPoint et Excel fournis)

Chantier du 21/12/2026. La personne fournit ses propres modèles pour que ses documents reprennent sa charte. Cette page décrit ce qui est en place (stockage, routes, analyse). Le branchement dans les générateurs et l'écran « Mes modèles » (section Perso) sont les étapes suivantes.

## Stockage

- Table `public.modeles_utilisateur` (migration `migrations/2026_12_21_modeles_utilisateur.sql`) : une ligne par modèle, avec le format (`word`, `powerpoint`, `excel`), le nom, `par_defaut`, `usage_auto` et l'analyse en JSON (`analyse_fichier`).
- Le fichier est dans R2, bucket logique `modeles-utilisateur`, sous `<user_id>/<identifiant><extension>`. Le chemin interne n'est jamais renvoyé par l'API.
- Un seul modèle par défaut par personne et par format (index unique partiel). Retirer le défaut remet aussi `usage_auto` à faux. `usage_auto` vaut faux au départ : le modèle ne sert que si la personne le demande.
- La table est liée au compte : `ON DELETE CASCADE`, purge dans `core/purge_compte.py` (le fichier R2 est supprimé après la transaction) et présence dans l'export des données (`/me/export`).

## Routes (`api/modeles_utilisateur.py`)

Toutes demandent un compte connecté et sont limitées à ses propres modèles. Un identifiant d'un autre compte donne une 404, comme un identifiant inexistant.

| Route | Rôle |
|---|---|
| `GET /api/modeles?format=` | Liste, sans l'analyse |
| `GET /api/modeles/{id}` | Détail avec l'analyse |
| `POST /api/modeles` | Ajout (fichier, nom facultatif) |
| `PATCH /api/modeles/{id}` | Nom, `par_defaut`, `usage_auto` |
| `PUT /api/modeles/{id}/fichier` | Remplacer le fichier (même format) |
| `GET /api/modeles/{id}/fichier` | Télécharger le fichier d'origine |
| `DELETE /api/modeles/{id}` | Supprimer la ligne et le fichier |

Formats acceptés : `.docx`, `.dotx`, `.pptx`, `.potx`, `.xlsx`, `.xltx`. Il n'y a aucun plafond de taille, comme la bibliothèque. La protection est le contrôle de l'archive (taille dépliée et rapport de compression).

## Analyse (`core/analyse_modele.py`)

À l'ajout et au remplacement, le fichier est vérifié puis analysé, sans rien écrire :

- Word : styles de titres et de texte, polices et couleurs du thème, page (taille, marges, orientation), en-tête et pied (texte, images, numéro de page), page de garde distincte, logo, colonnes.
- PowerPoint : mises en page et leurs zones, thème, nombre de masques, format de diapositive. Un modèle sans mise en page à zone de titre est refusé.
- Excel : feuilles, styles d'en-tête, formats de nombres, volet figé, filtre automatique, tableaux, graphiques, mise en forme conditionnelle, listes déroulantes, noms définis.

Les problèmes non bloquants sont rendus sous forme d'avertissements `{code, params}`, traduits par l'écran. Les erreurs bloquantes sont des codes d'erreur API (`MODELE_*`, voir `core/erreurs.py` et `lib/erreurs.ts` du frontend, en français et en anglais).

## Tests

`tests/test_analyse_modele.py` et `tests/test_api_modeles_utilisateur.py`.
