# Excel and LaTeX generation

[English version](./GENERATION_EXCEL_LATEX.md) · [Français](./GENERATION_EXCEL_LATEX.fr.md)

## Excel (`generer_document_excel`)

`core/generation_excel_riche.py` builds the workbook: several sheets, live formulas, number and date formats, column widths, colored headers chosen by the model, totals rows, assumption cells and charts.

`core/recalcul_excel.py` then recalculates a copy with LibreOffice. Formulas in error are reported to the model, together with the computed values. The delivered file is the openpyxl one. Without LibreOffice, the file is delivered with a "not verified" warning.

Formulas that could read a server file or call an address (`WEBSERVICE`, external references, `file:`, DDE) are written as plain text.

## LaTeX (`generer_document_latex`)

`core/compilation_latex.py` compiles the `.tex` with `pdflatex` before delivery. If it fails, nothing is delivered and the errors go back to the model (unless `accepter_erreurs` is set). The compiled PDF is the preview.

The source is untrusted: `openin_any=p` and `openout_any=p` block any file access outside the temporary folder and the TeX installation, shell escape is off, the environment holds no server secret, and time and memory are limited.

## Time limits

The duration limits of the internal tools can be changed with environment variables, without touching the code. Without a variable, the default applies. A value that is not a positive whole number is ignored.

| Variable | What it limits | Default |
|---|---|---|
| `CLASSINUS_LATEX_DUREE_MAX_SECONDES` | LaTeX compilation (`pdflatex`, also the process computing time limit) | 45 s |
| `CLASSINUS_EXCEL_RECALCUL_DUREE_MAX_SECONDES` | Excel recalculation by LibreOffice | 45 s |
| `CLASSINUS_OFFICE_DUREE_MAX_SECONDES` | Office document conversion by LibreOffice (the computing time limit is twice this value) | 60 s |
| `CLASSINUS_EXECUTION_CODE_DELAI_APPEL_SECONDES` | Transport delay of the MCP call to code execution and the browser | 300 s |

The size limits (5 MB for the Excel recalculation, 25 MB for the Office conversion) are not settings: they are written in the error message shown to the person. They are defined in `core/recalcul_excel.py` and `core/conversion_office.py`. The values live in `core/plafonds_reglables.py`. Tests: `tests/test_delais_outils_internes.py`.

## Server requirements

The `Dockerfile` installs the TeX Live packages and `libreoffice-calc`. `railpack.json` (Railway) does not install TeX: there, the `.tex` is delivered with a "not verified" warning.

## Tests

`python -m unittest test_generation_excel_riche test_compilation_latex`
