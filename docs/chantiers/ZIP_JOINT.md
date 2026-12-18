# Attached zip archives (read on demand, never unzipped automatically)

**English version** · [Version française](ZIP_JOINT.fr.md)

Added on 30 November 2026 at Bourama's request. A zip archive attached to the chat now behaves like any other attached document: it is not read automatically, it is stored with a real link, and the AI decides what to open.

## What was wrong

The zip was the only attachment still on the old behaviour. As soon as the file was picked, the server unzipped it in memory (`core/zip_chat.py`) and the message carried only the archive name, with no link. The list of files existed only for the turn of the send. On the next turn, or in the live channel (which never started the unzipping), the AI had no link and no list, and answered that it received nothing.

## How it works now

1. **Upload.** `POST /api/uploads/zip-fichier-chat` checks the file (a real zip, not empty, at most 200 MB, readable), stores it in the user's chat files and returns `url`, `nom`, `taille_octets`, `fichiers` and `resume`. Nothing is unzipped.
2. **Message.** The frontend writes the same block as for a document: `[Archive jointe : name]`, `Contenu non lu (archive zip, 1 MB, 12 files).` and `[Lien réel du fichier : url]`. That block stays in the history, so the link is there at every turn, in the chat and in the live channel.
3. **Tool.** As soon as such a block is in the message or the history of the user, `core/main.py` gives the model the tools of the category `archive_jointe`: `lire_zip_conversation`, `generer_bundle` and `gerer_skill`. The last two are there because the file list refers to them.
4. **Reading.** `lire_zip_conversation` takes the real link and a `mode`:
   - `infos`: the files of the archive, with size and type (or only a folder or a nested archive when `chemin` is given);
   - `texte`, `pages`, `recherche`, `tableaux`: ONE file of the archive, through exactly the same logic as an attached document (`lire_document_depuis_octets` in `core/lecture_document_conversation.py`).
   `chemin` is the path as listed. To enter a nested archive, levels are separated by `>`: `data.zip > course/notes.txt`.
5. **Changing the archive.** `generer_bundle` accepts the real link as `zip_de_depart` (the file is read again among the files of THAT user, never from a link of someone else). `gerer_skill` accepts it as `reference` for the action `importer_zip`.

## Limits and safeguards

- A file inside the archive is read up to 50 MB (`ZIP_MEMBRE_TAILLE_MAX_MO`), counted while reading, so a booby-trapped archive cannot fill the memory.
- A listing shows at most 200 files (`ZIP_LISTE_FICHIERS_MAX`); the AI then names a folder with `chemin`.
- Password protected, damaged or unreadable files are reported to the AI as text, never as an error of the application. A file that is not a readable zip is refused at upload with the code `ZIP_ILLISIBLE` (French and English message in `core/erreurs.py`).
- Folders `__MACOSX` and hidden files are ignored, as in the library import.
- The old routes (`/api/uploads/zip-chat/demarrer`, `zips_en_attente`, `gerer_fichier_conversation` with a token) are kept so that older versions of the Android and desktop apps keep working. They can be removed once those versions are gone.

## Code

| File | Role |
| --- | --- |
| `api/uploads.py` | The route `/zip-fichier-chat`. |
| `core/lecture_zip_conversation.py` | Archive information, file listing, path resolution, reading, detection of an attached archive. |
| `core/outils_lecture_zip.py` | The MCP tool `lire_zip_conversation`. |
| `core/lecture_document_conversation.py` | `lire_document_depuis_octets`, shared with the document tool. |
| `core/zip_edition.py`, `core/outils_generation_documents.py` | `generer_bundle` with the real link. |
| `core/skills_import_zip.py` | `importer_zip` with the real link. |
| `core/registre_outils.py`, `core/libelles_outils_anglais.py`, `core/main.py` | Label, English label, category and the moment the tools are given. |
| `skills_plateforme/lecture-fichiers/` | The platform skill that tells the AI which tool reads which file. |
| `migrations/2026_11_30_outil_lire_zip_conversation.sql` | Declares the tool as available on the platform. |
| `tests/test_lecture_zip_conversation.py` | Tests with real zips, Word and PDF files, nested archives, the upload route. |

No table or column holding user data is added: the archive is a normal chat file of the library, already covered by account deletion and data export.

## Putting it live

1. Deploy the backend code first (the frontend falls back to a name only block if the route is missing).
2. Apply the migration, on the staging database first, then production. The tool list is cached for 24 hours: redeploy or reload the tool catalogue.
3. Run the platform skills synchronisation (`python -m scripts.synchroniser_skills_plateforme simuler`, then `appliquer`) so the updated skill reaches the database.
4. Deploy the frontend.
