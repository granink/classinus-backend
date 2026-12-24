# Archives zip jointes (lues à la demande, jamais dézippées automatiquement)

[English version](ZIP_JOINT.md) · **Version française**

Ajouté le 30 novembre 2026 à la demande de Bourama. Une archive zip jointe au chat se comporte maintenant comme n'importe quel autre document joint : elle n'est pas lue automatiquement, elle est rangée avec un lien réel, et c'est l'IA qui décide ce qu'elle ouvre.

## Ce qui n'allait pas

Le zip était la seule pièce jointe restée sur l'ancien fonctionnement. Dès que le fichier était choisi, le serveur le dézippait en mémoire (`core/zip_chat.py`) et le message ne portait que le nom de l'archive, sans lien. La liste des fichiers n'existait que pour le tour de l'envoi. Au tour suivant, ou dans le canal en direct (qui ne lançait jamais le dézipage), l'IA n'avait ni lien ni liste, et répondait qu'elle ne recevait rien.

## Comment ça marche maintenant

1. **Envoi.** `POST /api/uploads/zip-fichier-chat` vérifie le fichier (un vrai zip, non vide, 200 Mo au plus, lisible), le range dans les fichiers de chat de l'utilisateur et renvoie `url`, `nom`, `taille_octets`, `fichiers` et `resume`. Rien n'est dézippé.
2. **Message.** Le frontend écrit le même bloc que pour un document : `[Archive jointe : nom]`, `Contenu non lu (archive zip, 1 Mo, 12 fichiers).` et `[Lien réel du fichier : url]`. Ce bloc reste dans l'historique : le lien est donc présent à chaque tour, dans le chat comme dans le canal en direct.
3. **Outil.** Dès qu'un tel bloc est dans le message ou dans l'historique de l'utilisateur, `core/main.py` donne au modèle les outils de la catégorie `archive_jointe` : `lire_zip_conversation`, `generer_bundle` et `gerer_skill`. Les deux derniers y sont parce que la liste des fichiers y renvoie.
4. **Lecture.** `lire_zip_conversation` prend le lien réel et un `mode` :
   - `infos` : les fichiers de l'archive, avec taille et type (ou seulement ceux d'un dossier ou d'une archive imbriquée si `chemin` est donné) ;
   - `texte`, `pages`, `recherche`, `tableaux` : UN fichier de l'archive, par exactement la même logique qu'un document joint (`lire_document_depuis_octets` dans `core/lecture_document_conversation.py`).
   `chemin` est le chemin tel qu'il est listé. Pour entrer dans une archive imbriquée, les niveaux sont séparés par `>` : `donnees.zip > cours/notes.txt`.
5. **Modifier l'archive.** `generer_bundle` accepte le lien réel comme `zip_de_depart` (le fichier est relu parmi les fichiers de CET utilisateur, jamais depuis le lien de quelqu'un d'autre). `gerer_skill` l'accepte comme `reference` pour l'action `importer_zip`.

## Limites et garde-fous

- Un fichier à l'intérieur de l'archive est lu jusqu'à 50 Mo (`ZIP_MEMBRE_TAILLE_MAX_MO`), compté pendant la lecture : une archive piégée ne peut pas remplir la mémoire.
- Une liste montre au plus 200 fichiers (`ZIP_LISTE_FICHIERS_MAX`) ; l'IA nomme alors un dossier avec `chemin`.
- Un fichier protégé par mot de passe, abîmé ou illisible est signalé à l'IA sous forme de texte, jamais comme une erreur de l'application. Un fichier qui n'est pas un zip lisible est refusé dès l'envoi avec le code `ZIP_ILLISIBLE` (message français et anglais dans `core/erreurs.py`).
- Les dossiers `__MACOSX` et les fichiers cachés sont ignorés, comme à l'import dans la bibliothèque.
- Les anciennes routes (`/api/uploads/zip-chat/demarrer`, `zips_en_attente`, `gerer_fichier_conversation` avec un jeton) sont conservées pour que les anciennes versions des applications Android et ordinateur continuent de fonctionner. Elles pourront être retirées quand ces versions auront disparu.

## Code

| Fichier | Rôle |
| --- | --- |
| `api/uploads.py` | La route `/zip-fichier-chat`. |
| `core/lecture_zip_conversation.py` | Informations d'archive, liste des fichiers, résolution du chemin, lecture, détection d'une archive jointe. |
| `core/outils_lecture_zip.py` | L'outil MCP `lire_zip_conversation`. |
| `core/lecture_document_conversation.py` | `lire_document_depuis_octets`, partagé avec l'outil des documents. |
| `core/zip_edition.py`, `core/outils_generation_documents.py` | `generer_bundle` avec le lien réel. |
| `core/skills_import_zip.py` | `importer_zip` avec le lien réel. |
| `core/registre_outils.py`, `core/libelles_outils_anglais.py`, `core/main.py` | Libellé, libellé anglais, catégorie et moment où les outils sont donnés. |
| `skills_plateforme/lecture-fichiers/` | Le skill de plateforme qui dit à l'IA quel outil lit quel fichier. |
| `migrations/2026_11_30_outil_lire_zip_conversation.sql` | Déclare l'outil comme disponible côté plateforme. |
| `tests/test_lecture_zip_conversation.py` | Tests avec de vrais zips, Word et PDF, archives imbriquées, route d'envoi. |

Aucune table ni colonne contenant des données utilisateur n'est ajoutée : l'archive est un fichier de chat ordinaire de la bibliothèque, déjà couvert par la suppression de compte et l'export des données.

## Mise en ligne

1. Déployer d'abord le code du backend (le frontend retombe sur un bloc avec le nom seul si la route manque).
2. Appliquer la migration, d'abord sur la base de staging, puis en production. La liste des outils est en cache 24 heures : redéployer ou recharger le catalogue d'outils.
3. Lancer la synchronisation des skills de plateforme (`python -m scripts.synchroniser_skills_plateforme simuler`, puis `appliquer`) pour que le skill mis à jour arrive en base.
4. Déployer le frontend.
