# Editing a passage from the Word, Excel or PowerPoint preview

**English version** · [Version française](EDITION_APERCU_WORD.fr.md)

From the preview of a Word document, an Excel workbook or a PowerPoint presentation created by Classinus, the person selects a passage (or cells, for Excel) and asks to rewrite it (shorter, simpler, more formal), writes what they want to change themselves (free instruction) or fixes it by hand. The code lives in `core/reecriture_passage.py` (Word and PowerPoint), `core/reecriture_cellules.py` (Excel) and `api/documents_apercu.py` (routes). The screen side is described in `docs/LECTEURS_PROPRES.md` of the frontend repository.

## The model is the person's model

The rewrite is done by the model the person picked in the Classinus selector, with the effort they set, exactly like a chat message. The code never imposes a model. The frontend sends `modele` and `effort`; `effort_valide_pour_modele` brings the effort back to a value that model allows. A missing or unknown model id is ignored and falls back to the usual fallback of `core/document_long.py:ecrire_texte`, as in the chat: it is never an error for the person.

## Two routes, two gestures

| Route | What it does | Saves anything? |
|---|---|---|
| `POST /api/documents/reecrire-passage` | The model proposes a text for `texte` according to `action` (`plus_court`, `plus_simple`, `plus_formel`, or `libre` with the `consigne` field). | No |
| `POST /api/documents/remplacer-passage` | Replaces `avant` with `apres` in the document `url` and saves a new copy. | Yes, a new copy |

Both require a signed-in account (typed 401 otherwise) and are rate limited (30 and 20 per minute).

## Free instruction

With `action` set to `libre`, the person writes what they want to change themselves (for example "add a numeric example" or "rephrase for middle school students"). The `consigne` field holds their text. The model receives the request and the passage, applies exactly that request, and answers with the modified passage as a single paragraph. Whitespace in the instruction is cleaned up. For the three preset actions, `consigne` is ignored.

| Situation | Error code | Status |
|---|---|---|
| `libre` without an instruction (empty or only whitespace) | `REECRITURE_CONSIGNE_VIDE` | 400 |
| Instruction longer than the limit | `REECRITURE_CONSIGNE_TROP_LONGUE` | 413 |

## A copy, never an overwrite

The replacement never touches the old file. It creates a new document (`documents/<id>.docx`, PDF preview included, table of contents refreshed) and files it in the person's library with the origin `ia_generee`. The old link, in the chat and in the library, still opens the old version: the person can always go back. The copy's name comes from the document title.

Only Word, Excel and PowerPoint documents created by Classinus (stored in `documents/`) can be edited: `charger_document_word_precedent` (Word), `charger_presentation_precedente` (PowerPoint) or `_charger_classeur_modifiable` (Excel) checks it, as for the chat re-reading a document. The type is chosen from the address extension (`.docx`, `.pptx`, `.xlsx`).

## How the passage is found in the file

The text selected in the preview does not always have the same whitespace as the file (non-breaking spaces, line breaks, double spaces). The search ignores these differences. It covers the paragraphs of the document body, tables included, and ordinary text (`w:t`).

The replacement never guesses:

| Situation | Error code | Status |
|---|---|---|
| Passage missing, or spanning two paragraphs | `REECRITURE_PASSAGE_INTROUVABLE` | 422 |
| Passage appears several times | `REECRITURE_PASSAGE_AMBIGU` | 409 |
| The paragraph contains a formula (it would be lost) | `REECRITURE_PASSAGE_AVEC_FORMULE` | 422 |
| Document that is not a Word file created by Classinus | `REECRITURE_DOCUMENT_NON_MODIFIABLE` | 422 |
| Empty new text | `REECRITURE_TEXTE_VIDE` | 400 |

Formatting is kept: the new text takes the style of the first text run touched, the other runs touched only lose the replaced part.

## PowerPoint presentations (19 December 2026)

Same gesture as for Word, on the slides (`remplacer_passage_pptx`). The search covers every paragraph (`a:p`) of every slide: titles, text boxes, shapes, groups, table cells. A line break inside a paragraph (`a:br`) counts as a space. The passage must fit in a single paragraph of one slide and be unique in the whole presentation, otherwise `REECRITURE_PASSAGE_INTROUVABLE` or `REECRITURE_PASSAGE_AMBIGU`, as for Word. The new text takes the style of the first piece touched. Formulas in a presentation are images, never selectable text, so there is no formula check. The copy is saved as `documents/<id>.pptx` with its preview, named after the presentation title (otherwise the title of the first slide, otherwise `presentation`).

## Excel workbooks (19 December 2026)

In a workbook, a text is not searched for: cells are designated. Two more routes, same principle (the model proposes, the person accepts, a copy is saved), logic in `core/reecriture_cellules.py`.

| Route | What it does | Saves something? |
|---|---|---|
| `POST /api/documents/reecrire-cellules` | The model rewrites each text of `textes` according to `action` (same actions and same free instruction as for a passage). Response: `textes`, in the same order. | No |
| `POST /api/documents/remplacer-cellules` | Replaces, in sheet `feuille` of workbook `url`, each cell of `cellules` (`cellule`: "B3", `avant`, `apres`) and saves a new copy. | Yes, a new copy `documents/<id>.xlsx` |

**A cell is addressed by its sheet and its coordinate**, never by its text: there is no "ambiguous passage" case (the same word "Total" in ten cells). `avant` only checks that the file is the one the person is looking at: for a text cell it must equal the text in the file (whitespace ignored), for a number it is ignored.

**The file is never saved again by openpyxl**, which would lose charts and other elements. openpyxl is only used to read and check. The replacement is made in the sheet XML: only the touched cell changes (its style is kept), every other part of the file is copied as is, in the same order. A text is written as an inline string (`inlineStr`), a number as a numeric value.

| Situation | Error code | Status |
|---|---|---|
| Sheet not in the workbook | `REECRITURE_FEUILLE_INTROUVABLE` | 422 |
| Invalid coordinate or given twice | `REECRITURE_CELLULE_INVALIDE` | 400 |
| Empty cell | `REECRITURE_CELLULE_VIDE` | 422 |
| Cell with a formula (it would be lost) | `REECRITURE_CELLULE_AVEC_FORMULE` | 422 |
| Cell covered by a merge (only the first one, top left, can be edited) | `REECRITURE_CELLULE_FUSIONNEE` | 422 |
| Date, checkbox or error | `REECRITURE_CELLULE_NON_MODIFIABLE` | 422 |
| Unreadable number in a number cell | `REECRITURE_CELLULE_NOMBRE_ATTENDU` | 422 |
| Seen text different from the text in the file | `REECRITURE_PASSAGE_INTROUVABLE` | 422 |
| Too many cells at once | `REECRITURE_CELLULES_TROP_NOMBREUSES` | 413 |

**A number written by hand** (`lire_nombre`) accepts "12,5", "1 234,50 €", "1.234,50" or "1,234.50". A single separator is the decimal mark, several of the same sign are thousands (in groups of three digits), and when both appear the last one is the decimal. As in Excel, in a cell with a percentage format, 12 or 12 % mean 0.12.

**Formulas follow.** Formulas stay intact. If the workbook has any, `fullCalcOnLoad` is set so Excel recalculates everything on opening. The results already saved in the file (the ones the Classinus preview reads) are recalculated by LibreOffice (same isolated run as `core/recalcul_excel.py`, on a copy without results to force it to calculate) and written back into the formula cells. Without LibreOffice the file stays valid and only those results keep their old value until the file is opened in Excel. Values cached inside charts are also refreshed by Excel on opening.

## Elements: pictures, tables, shapes, paragraphs (19 December 2026)

The code lives in `core/elements_document.py`. Two more routes, each saves a **new copy** (same rules as for a passage: the old file stays intact, the copy goes into the library, preview included):

| Route | What it does |
|---|---|
| `POST /api/documents/supprimer-element` | Removes the element designated by `repere` in the document `url` (Word or PowerPoint). |
| `POST /api/documents/transformer-element` | Moves and resizes a slide element according to `boite` (fractions of the slide). PowerPoint only: on Word, `ELEMENT_ACTION_NON_PRISE_EN_CHARGE` (422). |

Both require a signed in account and are limited to 20 per minute.

The `repere` says which element, without ever guessing:

| `type` | Fields | How the server finds it |
|---|---|---|
| `diapositive` | `diapositive` (from 1), `index`, `boite` (x, y, l, h) | Compares `boite` to the real position of each shape on the slide, with a 2% tolerance. If two shapes sit in the same place, `index` (rank measured in the preview) decides, otherwise `ELEMENT_AMBIGU` (409). No shape close enough: `ELEMENT_INTROUVABLE` (422). |
| `image` | `numero`, `total` | N-th picture of the document body. The file must hold exactly `total`, otherwise `ELEMENT_INTROUVABLE`. |
| `tableau` | `numero`, `total` | N-th table that is not inside another table, same rule on `total`. |
| `paragraphe` | `texte` | Paragraph outside tables whose text (whitespace ignored) is identical. Missing: `ELEMENT_INTROUVABLE`. Several: `ELEMENT_AMBIGU`. |

What is done to the file:

- **Delete, PowerPoint**: the shape is removed, and a picture's file is only kept if another shape on the slide still cites it.
- **Delete, Word**: a picture is removed with its paragraph if it held nothing else (no empty line left); a table cell always keeps one paragraph; a paragraph carrying a section break is not deleted. The table of contents is recomputed.
- **Move and resize**: the wanted box must keep the element visible and large enough (`ELEMENT_BOITE_INVALIDE`, 400). A title inheriting its place from the layout gets its own position. A table has its columns and rows scaled.

Other codes: `ELEMENT_REPERE_INVALIDE` (400, missing or inconsistent locator), plus the `REECRITURE_DOCUMENT_*` codes already described. All `ELEMENT_*` codes are in `core/erreurs.py` (French and English) and in the frontend `lib/erreurs.ts`.

Tests: `tests/test_elements_document.py`.

## Setting

`CLASSINUS_REECRITURE_PASSAGE_MAX_CARACTERES` (default 4000) sets the maximum size of a passage. Beyond it: `REECRITURE_PASSAGE_TROP_LONG` (413).

`CLASSINUS_REECRITURE_CONSIGNE_MAX_CARACTERES` (default 1000) sets the maximum size of the free instruction. Beyond it: `REECRITURE_CONSIGNE_TROP_LONGUE` (413).

`CLASSINUS_REECRITURE_CELLULES_MAX` (default 12) sets the maximum number of cells edited at once (each rewritten cell is one model call). Beyond it: `REECRITURE_CELLULES_TROP_NOMBREUSES` (413).

## Error codes

All `REECRITURE_*` codes are in `core/erreurs.py` (French and English) and in `lib/erreurs.ts` of the frontend. Both sides must stay in sync.

## Tests

`tests/test_reecriture_passage.py` (replacement, formatting, typed errors, the person's model), `tests/test_reecriture_cellules.py` (Excel workbooks: charts kept, numbers, formulas, errors, saved copy) and `tests/test_api_documents_apercu.py` (routes, sign-in required).
