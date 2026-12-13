# Excel and LaTeX generation

[English version](./GENERATION_EXCEL_LATEX.md) · [Français](./GENERATION_EXCEL_LATEX.fr.md)

## Excel (`generer_document_excel`)

`core/generation_excel_riche.py` builds the workbook: several sheets, live formulas, number and date formats, column widths, colored headers chosen by the model, totals rows, assumption cells and charts.

`core/recalcul_excel.py` then recalculates a copy with LibreOffice. Formulas in error are reported to the model, together with the computed values. The delivered file is the openpyxl one. Without LibreOffice, the file is delivered with a "not verified" warning.

Formulas that could read a server file or call an address (`WEBSERVICE`, external references, `file:`, DDE) are written as plain text.

## LaTeX (`generer_document_latex`)

`core/compilation_latex.py` compiles the `.tex` with `pdflatex` before delivery. If it fails, nothing is delivered and the errors go back to the model (unless `accepter_erreurs` is set). The compiled PDF is the preview.

The source is untrusted: `openin_any=p` and `openout_any=p` block any file access outside the temporary folder and the TeX installation, shell escape is off, the environment holds no server secret, and time and memory are limited.

## Server requirements

The `Dockerfile` installs the TeX Live packages and `libreoffice-calc`. `railpack.json` (Railway) does not install TeX: there, the `.tex` is delivered with a "not verified" warning.

## Tests

`python -m unittest test_generation_excel_riche test_compilation_latex`
