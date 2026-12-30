# Equation numbers, header, PDF with the Word file and compliance with the request

[English version](GENERATION_CONFORMITE.md) · [Version française](GENERATION_CONFORMITE.fr.md)

Four additions to the `generer_document_word` tool, made on 19 December 2026 after a real case: a person had asked for a treatise "journal style, two columns, Word and PDF", and the delivered file had no columns, no PDF and no equation numbers on the right. The code lives in `core/generation_word_riche.py` (building the file), `core/conformite_documents.py` (checking), `core/generation_documents.py` (PDF and wiring) and `core/outils_generation_documents.py` (parameters and description given to the model).

## Equation number on the right

A displayed formula that ends with `\tag{1.4}` is written with its number against the right edge, in parentheses (`\tag*{1.4}`: without parentheses). The formula stays a real Word equation, centred in its cell.

The layout is a borderless table with one row and two cells: the formula, then the number. This is deliberate: a single-paragraph Word equation cannot carry a right-hand number in a way that LibreOffice (used for the check and the preview) understands, whereas a table renders the same everywhere. The table width follows where the text is being written: the whole page, or one column when columns are open. Two numbered formulas in a row are separated by a tiny paragraph, otherwise Word would merge the two tables. Inside a box (`:::theoreme`), the box background is carried over to both cells.

## Running header

`en_tete` writes a discreet line (italic, small, thin rule below) at the top of every page. With a cover page, the cover has no header but keeps its page number. The text is kept in the file properties so a document written in several calls keeps it. The section breaks added for columns remove the "different first page" setting, which only applies to the first section.

## PDF delivered with the Word file

`formats=["docx", "pdf"]`, on the last call, adds a line `Version PDF (même mise en page) : <link>` to the answer and stores the PDF in the library next to the Word file. The PDF is made **from the same Word file**, so with the same columns, equations and header: the PDF preview already made for the chat when it exists, otherwise a local conversion (`core/pagination_word.py`). If no PDF can be made, an `Attention` line tells the model, which tells the person.

## Compliance with the request

On the first call the model copies into `exigences` what the person explicitly asked for:

| Form | Checked on the file |
|---|---|
| `colonnes:2` (or 3) | at least half of the text is in sections with 2 or more columns |
| `pdf` | a PDF was made in the call |
| `sommaire` | the file contains a table of contents |
| `page_de_garde` | a title followed by a page break at the start of the file |
| `paysage` | the first section is landscape |
| `en_tete` | a non-empty header exists |
| `equations_numerotees` | at least one formula has its number on the right |
| `interdit:<phrase>` | the phrase appears nowhere in the text (compared without accents, capitals or punctuation, as whole words) |

A request of another kind ("complete proofs", "no table of contents") may be written out in full: the server reminds the model of it at the end without being able to check it.

After the finished file is built (the last call of a document written in several calls), the server reads the file and compares. Each gap becomes a line `Attention : La vérification de conformité à la demande signale : Demandé : ... Constaté : ... Corrige : ...` in the tool answer. The model fixes it and calls the tool once more; if the gap remains, it delivers and says so.

No model is called: it is counting on the file, fast, free and identical from one try to the next. Requirements given on the first call are kept in the file properties and added to those of the last call. A file that cannot be read never makes the generation fail (empty list of gaps).

Setting: the `DOCUMENTS_CONFORMITE` environment variable set to `0` turns the check off (read at each call, like `DOCUMENTS_CONTROLE_VISUEL`).

## PowerPoint, Excel and PDF

Since 30 December 2026, `generer_document_powerpoint`, `generer_document_excel` and `generer_document` also take `exigences` (`core/conformite_formats.py`), checked on the finished file of the last call:

| Tool | Forms |
|---|---|
| PowerPoint | `diapositives:N` (N, or up to 2 more for cover and contents), `graphique[:N]`, `tableau`, `images`, `notes`, `interdit:<phrase>` |
| Excel | `feuilles:N`, `feuille:<name>`, `colonne:<header>`, `totaux`, `graphique[:N]`, `liste_deroulante`, `interdit:<phrase>` |
| PDF | `pages:N` (10 % tolerance, at least 1 page), `sommaire`, `paysage`, `interdit:<phrase>` |

Unlike Word, these requirements are not stored in the file: the model gives them on the last call. Documents built by hand in the code workspace are not checked.

## Known limits

- The PDF tool `generer_document` also converts `\tag`: formula centred, number on the right (20/12/2026).
- The server does not see the person's message: it only checks what the model copied into `exigences`. A forgotten requirement is not checked.
- The depth of the content (complete proofs, accuracy) depends on the model; the server can only spot forbidden phrases.

## Tests

`tests/test_conformite_documents.py` (reading the requirements, checking, PDF, MCP tool) and `tests/test_generation_word_riche.py`, class `TestNumeroDEquationEtEnTete` (equation number, header, storing).

## Text written by the model

`core/texte_genere.py` removes control characters before a Word file is built and restores badly escaped LaTeX commands such as `\frac`. A PowerPoint chart whose labels are in Chinese, Japanese or Korean, when nothing else in the presentation is, is refused so the model rewrites them.
