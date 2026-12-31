# Visual check and several versions of documents

[English version] · [Version française](GENERATION_CONTROLE_ET_VERSIONS.fr.md)

Two improvements to the `generer_document_word`, `generer_document` (PDF) and `generer_document_powerpoint` tools, added on 18 December 2026. They change nothing in the interface: everything happens on the server, and the person only sees better files and, sometimes, several choices.

## Visual check

After a file is built, the server measures the real rendering of the pages and adds lines `Attention : Le contrôle visuel du rendu signale ...` to the tool answer. The model fixes its content and calls the tool again (once, see the tool description).

A second look is done by the model the person chose in Classinus, never by another model picked by the server: the answer of a finished Word, PDF or PowerPoint file asks that model to look at the rendered pages itself (`voir_image` action of `gerer_execution_code`) and to fix any clear defect before saying the file is ready.

For an Excel workbook, the image `voir_image` shows the model is rendered from a copy where every sheet is fitted to one page wide, so it sees all the columns (`core/apercu_classeur.py`). The person's file does not change. Beyond 25 columns the sheet keeps its own pagination.

The rendering comes from a PDF:

- PDF: the one WeasyPrint just produced, no conversion.
- Word, PowerPoint and Excel: a local conversion to PDF with LibreOffice (`core/pagination_word.py`, function `pdf_du_fichier`). One conversion at a time, with limited time and memory. For Word, the same conversion serves the check, the page count (`pages_demandees`) and the page limit for versions.

This PDF is measured with pypdfium2 (`core/controle_visuel.py`), with no model call: fast, free and identical from one try to the next.

| Defect looked for | Word and PDF | PowerPoint | Excel (printed pages) |
|---|---|---|---|
| Words printed on top of each other (31 December 2026) | yes | yes | no |
| Text leaving its coloured block (31 December 2026) | yes | yes | no |
| Text or image touching or crossing the edge | yes (table too wide, line that does not wrap) | text only | yes (chart too big, very wide column) |
| Empty page (a lone page number counts as empty) | yes | yes | yes |
| Almost empty last page (20 words or fewer) | yes, if the document has at least 2 pages | no | no |
| Cell showing `###` (column too narrow for a number or a date) | no | no | yes |

Rules:

- The check never makes a generation fail. Conversion impossible, unreadable PDF or LibreOffice missing: no warning and the file is delivered as before.
- It runs only on the final file: not on intermediate parts of a document written over several calls (`suite_a_venir`), nor on a presentation with `partie_intermediaire=true`.
- Excel (added on 19 December 2026) is checked by `generer_document_excel` on the final file only (not on a part written with `suite_a_venir`), after the formula recalculation of `core/recalcul_excel.py`, which stays a separate check. The conversion uses the print setup of each sheet (fitted to one page width).
- Documents from `generer_document_long` are not checked.

## Several versions to choose from

The `autres_versions` parameter (a list of styles) asks for extra versions of the same content. Each style picks colors and fonts (Word and PDF: `couleurs`, `police`, `police_titres`; PowerPoint: `couleurs`, `decor`, `police_titre`, `police_corps`). The model chooses the styles itself, no theme is imposed. The server builds each version without the model rewriting the text.

Since 26 December 2026, versions are systematic: for a new Word, PDF or PowerPoint document, the model must propose the styles (with their colors), and the server fills in whatever is missing, without refusing the call. For a document written over several calls, only the beginning gets versions, the person chooses, then the rest starts from the chosen link. A presentation built on the person's own template has one version. The links of a set end with `#version-N-lot-X`, which makes the site show the choose button. When the document is complete, the link ends with `-fini`: no button, and a presentation's colors are offered directly.

The tool schema sent to the model marks `autres_versions` as required and describes each style, so the model gives them on the first call instead of learning it from a refusal. Groq models are the exception: they reject the whole call when a required field is missing.

Safeguards, because each version costs build time:

- A maximum number of versions, pages and slides (table below). Above the maximum, only the first version is made and the answer says so.
- If the page count could not be obtained, no other version is made.
- Never for a document written over several calls, nor for a presentation with `url_presentation`: the style of the beginning is kept for the continuation.
- Extra versions have no sent PDF preview (the external conversion service quota is kept for the main file). The app reader opens the file directly.
- The model must use it only for documents where seeing several looks helps the person (CV, cover letter, brochure, invitation, presentation). This instruction is in the tool descriptions and in the skills.

In the library, files are named `Title (v1)`, `Title (v2)`, `Title (v3)` (names without any language word). Without versions, the name stays `Title`.

## Settings (environment variables)

| Variable | Role | Default |
|---|---|---|
| `DOCUMENTS_CONTROLE_VISUEL` | `0` turns the visual check off | on |
| `DOCUMENTS_CONTROLE_PAGES_MAX` | above this, no check (pages or slides); higher than the 300 pages of the long document mode, so every document is checked in full | 400 |
| `DOCUMENTS_VERSIONS_MAX` | number of versions, the first included | 3 |
| `DOCUMENTS_VERSIONS_PAGES_MAX` | most pages allowed for several versions (Word, PDF) | 8 |
| `DOCUMENTS_VERSIONS_DIAPOS_MAX` | most slides allowed for several versions (PowerPoint) | 15 |

Values are read on every call, and the description given to the model picks them up when the server starts. The measuring thresholds (distance to the edge, words of an almost empty last page) are in `PARAMETRES` of `core/controle_visuel.py`.

## Document templates

The `documents-modeles` skill (`skills_plateforme/documents-modeles/`) gives the structure of the most requested documents: CV, cover letter, formal letter, internship report, exam with answer key, course sheet, business plan, quote and invoice, meeting minutes, application file, project pitch, invitation. It is published when the server starts, like the other platform skills.

## Tests

`test_controle_visuel.py` (measures on built PDFs, and on a real Word file if LibreOffice is installed; the Excel measures are in `test_generation_excel_avance.py`, which also uses a real rendering when possible) and `test_versions_documents.py` (limits, refusals, multi-call documents, library names, MCP tools).

## See a presentation in several colors

Added on 27 December 2026. Once a version is chosen, the reader offers color swatches.

- For every new presentation, the model gives 3 palettes suited to the subject (`autres_couleurs`). No file is built at that point.
- The slide content is kept next to the file (`documents/<id>.contenu.json`) and deleted with it.
- `GET /api/documents/couleurs?url=` returns the palettes, `POST /api/documents/couleurs` (`url`, `rang`) builds the file on tap, then reuses it.
- More palettes are added by calling the tool again with `url_presentation`, empty `diapositives` and `autres_couleurs`. The tool then returns the link, marked `#couleurs-lot-X`: its card comes back in the reply with the new swatches.
- Long presentation: the link ends with `-suite` and the rest waits for the “Continue” button.
- No colors for a presentation built on the person's own template, nor for presentations created before this addition.
- A completed long presentation, or one modified afterwards, keeps its palettes: its link ends with `#couleurs-lot-X` and the reader offers the colors.

Code: `core/couleurs_presentation.py`, `api/couleurs_presentation.py`. Test: `test_couleurs_presentation.py`.

## Documents made by code execution, and right-to-left writing

A Word, PowerPoint, Excel or PDF file taken out of the code workspace (single file or ZIP archive) goes through the same page and formula checks as the generation tools (`core/controle_fichier_code.py`).

Arabic and Hebrew paragraphs produced by the generation tools are laid out right to left in Word, PowerPoint and PDF, and tables are mirrored (`core/rtl_documents.py`). Charts and slide decorations are not mirrored.
