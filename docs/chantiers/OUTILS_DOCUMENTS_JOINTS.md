# Working on attached documents (edit a file, work on PDFs)

**English version** · [Version française](OUTILS_DOCUMENTS_JOINTS.fr.md)

Added on 21 November 2026 at Bourama's request. When a user attaches a document to the chat, Classinus can now change it and hand back a new file, instead of only reading it or creating a brand new one. The original is never modified: every tool produces a NEW file, saved in the user's library under the origin "AI generated".

## The tools

Five tools on the `generation` MCP server (chat only). They are NOT on the public MCP server (`core/serveur_mcp_espace.py`): adding them there needs Bourama's explicit approval.

| Tool | What it does |
| --- | --- |
| `modifier_document_conversation` | Edits an attached Word (.docx), Excel (.xlsx) or PowerPoint (.pptx) file with a list of operations. |
| `fusionner_pdf` | Merges 2 to 20 attached PDFs, in the order given. |
| `decouper_pdf` | Splits a PDF by page ranges (`["1-3", "4-6"]`) or every N pages. 20 files at most per call. |
| `tourner_pages_pdf` | Rotates some or all pages by 90, 180 or 270 degrees. |
| `remplir_formulaire_pdf` | Two steps: called without values it lists the form fields (no file created); called with values it fills them. |

Reading tables from a PDF is not a new tool: it is a new mode, `tableaux`, of the existing `lire_document_conversation`. It returns Markdown tables, only for pages that have native text (a scan has no recognisable table).

Page, slide, row and sheet numbers start at 1, as on screen.

## Operations of `modifier_document_conversation`

The model sends a list; they run in order on a copy in memory. If one fails, **nothing is delivered** and the message names the failing operation, so a file is never half edited.

- **Word**: `remplacer_texte` (body, tables, headers and footers, formatting kept), `ajouter_paragraphe`, `ajouter_titre`, `supprimer_paragraphe`, `ajouter_tableau`, `mettre_en_forme`, `inserer_image`, `inserer_graphique` (editable in Word), `colorer_tableau`.
- **Excel**: `definir_cellule` (a value starting with `=` stays a formula), `ajouter_ligne`, `ajouter_colonne`, `supprimer_ligne`, `ajouter_feuille`, `renommer_feuille`, `mettre_en_forme`, `largeur_colonne`, `inserer_image`, `inserer_graphique`. Formulas and references follow deleted rows and renamed sheets.
- **PowerPoint**: `remplacer_texte`, `ajouter_diapositive`, `supprimer_diapositive`, `modifier_notes`, `mettre_en_forme`, `fond_diapositive`, `inserer_image`, `inserer_graphique`.

## When to use the tool, when to use the sandbox

The Word, Excel and PowerPoint platform skills (`skills_plateforme/documents-*`) already had a method to modify a file: copy it into the code sandbox and edit it with a library. Both stay, and section 3 of each skill now says which to choose:

- **What the tool can do** (text, cells, formatting, colours, images, charts): the tool. No sandbox, no network, faster.
- **The rest** (theme, layout, conditional formatting, moving elements): the sandbox method of the skill.

The PDF skill (`documents-pdf`) follows the same split: the four PDF tools for merging, splitting, rotating and filling a standard form on attached PDFs, and the sandbox for everything else (watermark, password, OCR, precise layout). The reading skills (`lecture-pdf`, `lecture-fichiers`) point to the new `tableaux` mode.

**Fallback (25 December 2026).** To change an existing document, Classinus does not recreate it, unless the person asks to redo it. When the tool is not enough, it edits the same file in the sandbox. The tool descriptions tell the model so, `gerer_execution_code` is offered together with `modifier_document_conversation` (`DEPENDANCES_OUTILS`), and a failed operation points to the sandbox.

## Limits

- The files the user attached to the conversation, and the files Classinus generated for them (Word, Excel, PowerPoint, PDF, image, audio, video), found by the library link as well as by the generation link (20 December 2026). The scope stays strict on the account: an invented link, a link from another account, or a file the person never received returns nothing. The lookup is `retrouver_fichier` (`core/lecture_media_conversation.py`), so it also serves reading documents, zip archives, audio and video. Every edit creates a new file, the original is never overwritten.
- Old Office formats (.doc, .xls, .ppt) cannot be edited. A password protected PDF cannot be opened.
- Only standard PDF forms (AcroForm) are filled, not XFA forms or flat documents.
- Maximum file size: 25 MB, changed with the environment variable `DOCUMENT_TRAVAIL_TAILLE_MAX_MO` (`core/limites_media.py`).
- Excel: since December 25, 2026 the workbook is no longer rebuilt. Only the modified parts are rewritten, so existing text boxes, buttons, sparklines and charts are kept. Macros (.xlsm) are not supported.

## Code

| File | Role |
| --- | --- |
| `core/modification_fichiers_office.py` | Word, Excel and PowerPoint operations: bytes in, bytes out. |
| `core/xlsx_paquet.py`, `core/xlsx_fidele.py`, `core/xlsx_references.py`, `core/xlsx_objets.py` | Excel edited in place, without rebuilding. |
| `core/retouche_word.py`, `core/retouche_pptx.py`, `core/retouche_commun.py` | Formatting, images and charts. |
| `core/travail_pdf.py` | Merge, split, rotate, form fields and tables, with pypdf and pdfplumber. |
| `core/outils_travail_documents.py` | The five MCP tools: find the attached file, publish the result, save it to the library. |
| `core/lecture_document_conversation.py` | The new `tableaux` reading mode. |
| `migrations/2026_11_21_outils_travail_documents.sql` | Declares the five tools as available on the platform. |
| `tests/test_travail_documents.py`, `tests/test_outils_travail_documents.py` | Tests with real Word, Excel, PowerPoint and PDF files. |

Wiring: display label and icon in `core/registre_outils.py` (`REGISTRE_AFFICHAGE_OUTILS`), English labels in `core/libelles_outils_anglais.py`, categories `generation_documents` and `document_joint`, and `core/main.py` gives the tools to the model as soon as a document is attached.

## Putting it live

1. Deploy the backend code.
2. Apply the migration, on the staging database first, then production. Without it the tools exist in the code but are never offered to the model (the list is cached for 24 hours, so redeploy or reload the tool catalogue).
3. Run the platform skills synchronisation (`python -m scripts.synchroniser_skills_plateforme simuler`, then `appliquer`) so the updated skills reach the database.

No table or column holding user data is added, so nothing changes for account deletion or data export: generated files go through the existing library, already covered.
