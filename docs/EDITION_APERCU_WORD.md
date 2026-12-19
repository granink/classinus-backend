# Editing a passage from the Word or PowerPoint preview

**English version** · [Version française](EDITION_APERCU_WORD.fr.md)

From the preview of a Word document or a PowerPoint presentation created by Classinus, the person selects a passage and asks to rewrite it (shorter, simpler, more formal), writes what they want to change themselves (free instruction) or fixes it by hand. The code lives in `core/reecriture_passage.py` (logic) and `api/documents_apercu.py` (routes). The screen side is described in `docs/LECTEURS_PROPRES.md` of the frontend repository.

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

Only Word and PowerPoint documents created by Classinus (stored in `documents/`) can be edited: `charger_document_word_precedent` (Word) or `charger_presentation_precedente` (PowerPoint) checks it, as for the chat re-reading a document. The type is chosen from the address extension (`.docx` or `.pptx`).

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

## Setting

`CLASSINUS_REECRITURE_PASSAGE_MAX_CARACTERES` (default 4000) sets the maximum size of a passage. Beyond it: `REECRITURE_PASSAGE_TROP_LONG` (413).

`CLASSINUS_REECRITURE_CONSIGNE_MAX_CARACTERES` (default 1000) sets the maximum size of the free instruction. Beyond it: `REECRITURE_CONSIGNE_TROP_LONGUE` (413).

## Error codes

All `REECRITURE_*` codes are in `core/erreurs.py` (French and English) and in `lib/erreurs.ts` of the frontend. Both sides must stay in sync.

## Tests

`tests/test_reecriture_passage.py` (replacement, formatting, typed errors, the person's model) and `tests/test_api_documents_apercu.py` (routes, sign-in required).
