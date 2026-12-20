# Visual check and several versions of documents

[English version] · [Version française](GENERATION_CONTROLE_ET_VERSIONS.fr.md)

Two improvements to the `generer_document_word`, `generer_document` (PDF) and `generer_document_powerpoint` tools, added on 18 December 2026. They change nothing in the interface: everything happens on the server, and the person only sees better files and, sometimes, several choices.

## Visual check

After a file is built, the server measures the real rendering of the pages and adds lines `Attention : Le contrôle visuel du rendu signale ...` to the tool answer. The model fixes its content and calls the tool again (once, see the tool description).

A second look follows the measures: a vision model (Gemini) sees the rendered pages as images and reports clear defects the measures cannot see (unreadable text, overlapping elements, cut images, formulas left as code, large empty areas). Its lines start with `En regardant le rendu, on voit`. It covers Word, PDF, PowerPoint and Excel (same switch, so Excel pages are also shown to the vision model), looks at 12 pages at most (spread evenly), never fails a generation, and gives up after 45 seconds.

The rendering comes from a PDF:

- PDF: the one WeasyPrint just produced, no conversion.
- Word, PowerPoint and Excel: a local conversion to PDF with LibreOffice (`core/pagination_word.py`, function `pdf_du_fichier`). One conversion at a time, with limited time and memory. For Word, the same conversion serves the check, the page count (`pages_demandees`) and the page limit for versions.

This PDF is measured with PyMuPDF (`core/controle_visuel.py`), with no model call: fast, free and identical from one try to the next.

| Defect looked for | Word and PDF | PowerPoint | Excel (printed pages) |
|---|---|---|---|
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
| `DOCUMENTS_CONTROLE_PAGES_MAX` | above this, no check (pages or slides) | 60 |
| `DOCUMENTS_CONTROLE_VISION` | `0` turns the vision model's look off | on |
| `DOCUMENTS_CONTROLE_VISION_PAGES` | most pages or slides shown to the vision model | 12 |
| `GEMINI_MODELE_CONTROLE_VISUEL` | vision model for this look (else the image analysis model) | `gemini-2.5-flash` |
| `DOCUMENTS_VERSIONS_MAX` | number of versions, the first included | 3 |
| `DOCUMENTS_VERSIONS_PAGES_MAX` | most pages allowed for several versions (Word, PDF) | 8 |
| `DOCUMENTS_VERSIONS_DIAPOS_MAX` | most slides allowed for several versions (PowerPoint) | 15 |

Values are read on every call, and the description given to the model picks them up when the server starts. The measuring thresholds (distance to the edge, words of an almost empty last page) are in `PARAMETRES` of `core/controle_visuel.py`.

## Document templates

The `documents-modeles` skill (`skills_plateforme/documents-modeles/`) gives the structure of the most requested documents: CV, cover letter, formal letter, internship report, exam with answer key, course sheet, business plan, quote and invoice, meeting minutes, application file, project pitch, invitation. It is published when the server starts, like the other platform skills.

## Tests

`test_controle_visuel.py` (measures on built PDFs, and on a real Word file if LibreOffice is installed; the Excel measures are in `test_generation_excel_avance.py`, which also uses a real rendering when possible) and `test_versions_documents.py` (limits, refusals, multi-call documents, library names, MCP tools).
