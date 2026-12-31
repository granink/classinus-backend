# Excel workbook generation

**English version** · [Version française](GENERATION_EXCEL.fr.md)

The `generer_document_excel` tool builds an `.xlsx` file from column names and rows. The code lives in `core/generation_excel_riche.py` (workbook construction, no storage and no network), `core/generation_excel_avance.py` (conditional colours, dropdown lists, real Excel tables), `core/generation_documents.py` (storage, PDF preview, reloading a previous workbook) and `core/outils_generation_documents.py` (MCP tool and the description given to the model).

## What the workbook contains

- Several sheets (`feuilles`, up to 20), or one sheet from `en_tetes` and `lignes`. Sheet names are cleaned (Excel forbids `\ / ? * [ ] :`) and made unique.
- Colours and font chosen by the AI for each workbook, with no theme imposed. `couleurs` is required in the tool: `{"principale", "accent", "texte"}`. Header text and cell text are adjusted so they stay readable. With no colour, a hue is derived from the title. Chart series use the same palette.
- Column formats (`formats`, a list or `{column: format}`): `texte`, `entier`, `decimal`, `montant`, `pourcentage`, `date`, `heure`, `date_heure`. In a column with a number or date format, texts such as `12,5`, `15%`, `1 200,50 €` or `13/12/2026` are converted to real numbers and dates. Columns with no format keep their texts as they are (an identifier such as `007` is never turned into a number).
- Live formulas: a value starting with `=`. The AI may write French function names (`SOMME`, `SI`) and `;` separators: they are converted to the English names and commas that the file format requires.
- Charts (`graphiques`): `colonnes`, `barres`, `ligne`, `camembert`, `nuage` (scatter plot) or `aire` (area), with `categories` and `valeurs` given by column name or number. They are placed below the data (to the right beyond 40 rows). A scatter plot needs numbers in `categories` (the horizontal axis) and draws points only. Several area series are stacked unless `empile` is `false`. Aliases such as `nuage_de_points`, `scatter` and `area` are accepted.
- Automatic layout: coloured frozen header, filters, alternating row shading, column widths fitted to the content, and printing fitted to one page width (landscape when there are 7 columns or more, header repeated).

All visual settings are in `PARAMETRES` of `core/generation_excel_riche.py` and `core/generation_excel_avance.py`.

## Conditional colours, dropdown lists and real tables (19 December 2026)

Three keys go in each sheet object of `feuilles`, or are tool parameters for the single sheet given by `en_tetes` and `lignes`. The code is in `core/generation_excel_avance.py`. Nothing here removes or changes an existing option.

**`mise_en_forme_conditionnelle`**: a list of rules that colour cells from their values, so the colour follows when a value changes (a colour painted by hand does not).

| `regle` | Needs | Result |
|---|---|---|
| `superieur`, `superieur_ou_egal`, `inferieur`, `inferieur_ou_egal` | `colonne`, `valeur` | cells compared with a number, a cell such as `$H$1`, or a formula |
| `egal`, `different` | `colonne`, `valeur` | same, and a text is accepted |
| `entre` | `colonne`, `valeur`, `valeur2` | cells between the two values |
| `texte_contient` | `colonne`, `valeur` | cells containing the text |
| `doublons`, `vide` | `colonne` | repeated values, empty cells |
| `formule` | `formule` | free formula written for the first data row (`=$D2>$C2`); without `colonne` it covers the whole table |
| `echelle_couleurs` | `colonne` | colour gradient; `couleurs` gives 2 or 3 colours, smallest to largest (default red, yellow, green) |
| `barres` | `colonne` | data bars |

Options: `couleur` (`vert`, `rouge`, `jaune`, `orange`, `bleu`, `gris`, or a hexadecimal code; with none, the workbook accent lightened, always readable), `ligne_entiere` (colours the whole row from the column's value; not for `echelle_couleurs`, `barres`, `doublons`), `gras`. Symbols (`>`, `<=`, `=`...) are accepted as `regle`. Rules cover the data rows. At most 20 rules per sheet. A comparison to a cell is always made absolute (`h1` becomes `$H$1`); to compare with another column of the same row, use `formule`.

**`listes_deroulantes`**: a list of `{colonne, valeurs}` (the choices) or `{colonne, plage}` (cells such as `Parametres!$A$2:$A$10`). The cell offers a menu and refuses other values (`autoriser_autre=true` only warns). The list also covers the 500 rows below the data, so added rows are protected, except when a totals row follows the data. `message_aide`, `titre_aide`, `message_erreur` and `titre_erreur` come from the model in the workbook language; without them Excel shows its own messages in the person's language. A list written in the cell is limited to 255 characters by Excel: a longer list, or a choice containing a comma or a quote, goes to a hidden sheet named `_listes` at the end of the workbook. If data in the column is not among the choices, a warning says so. A `plage` is checked strictly (no other workbook, no program call).

**`tableau`**: `true` declares the data as a real Excel table (name `Tbl<sheet number>_<sheet name>`, style `TableStyleLight1`, header filters, rows that grow by themselves with their formulas and colours). The header colours of the workbook are kept; the alternating rows come from the table style instead of cell fills, and the usual filter is replaced by the table's own. A table needs filled, distinct headers that do not start with `=`, at least one data row, and no free cell (`cellules`) inside the data area: otherwise it is ignored with a warning and the sheet keeps its usual filter. With `totaux`, the totals row is separated from the table by one empty row, so the table can grow into that space. A table does not grow while the sheet is protected (`protection`): the combination is allowed but returns a warning.

Continuation over several calls: rules and lists asked again are not duplicated, `tableau` stays on once asked. All warnings (unknown rule type, missing column, invalid colour, refused formula) are returned as `Attention` lines; a rule that fails is ignored and never makes the workbook fail.

## Visual check

With the final file, the server converts the workbook to PDF (LibreOffice, same conversion as Word and PowerPoint) and adds a warning when cells show `###` instead of their value (column too narrow for a number or a date) or when content touches the edge of the printed page. See [Visual check and several versions](GENERATION_CONTROLE_ET_VERSIONS.md). Formula recalculation is a separate check, described below.

## What is corrected or refused

Every correction is listed in the tool answer as a line `Attention : ...`, so the AI can check it or tell the user.

| Case | Behaviour |
|---|---|
| Invisible control characters in a text | Removed (Excel refuses the whole file otherwise) |
| Text longer than 32767 characters | Cut |
| List or object in a cell | Written as text |
| Rows shorter or longer than the header | Padded with empty cells, or cut |
| `NaN` or infinite number | Left empty |
| Dangerous formula (`HYPERLINK`, `WEBSERVICE`, `CALL`, `IMPORTXML`..., external workbook, `cmd\|...` program call) | Kept as plain text, never executed |
| Formula with unbalanced parentheses or quotes, or longer than 8000 characters | Kept as plain text (Excel would otherwise offer to repair the file) |
| Unknown format, unknown column, unknown chart type | Ignored or replaced, with a warning |
| More than 300000 cells, more than 20 sheets | Refused with a clear message |

Texts starting with `+`, `-` or `@` are never treated as formulas.

## Large workbooks

Data produced by a rule or a calculation (thousands of made-up rows, a series, a computed table) is never typed into tool calls: the AI is told (tool description and the Excel skill, 17/12/2026) to write a short openpyxl program in the code sandbox that generates the rows and writes the totals as real formulas. The file then goes through the recalculation described below (`completer_resultats`) when its link is published.

Typed data:

A single tool call is limited by the model's reply length, so many rows are written over several calls:

1. First call: title, colours, formats, charts and the first rows, with `suite_a_venir=true`. The data is kept in storage next to the file (`documents/<identifier>_classeur.json`), no PDF preview is converted and nothing is added to the library.
2. Following calls: `suite_du_classeur` receives the link returned by the previous call, and only the new rows are given. With `en_tetes` and `lignes` they go into the single sheet; with `feuilles` they go into the sheet of the same name, or a new sheet. Title, colours, font, formats and charts from the start are kept.
3. Last call: `suite_a_venir=false`. It delivers the final workbook and its preview, and saves it in the library.

The whole workbook is rebuilt from the stored data at each call, because the library that writes the files (`openpyxl`) loses charts when it reopens a file. Charts therefore always cover all rows. Only links to our own generated files are accepted for `suite_du_classeur`.

## Totals, assumption cells and recalculation

Inside each sheet object the AI can also give:

- `totaux`: `{"Amount": "somme"}` (also `moyenne`, `min`, `max`, `nombre`) adds a totals row made of live formulas, with `libelle_total` as its word, in the language of the workbook.
- `cellules` and `formats_cellules`: free cells such as `{"G1": "Rate", "H1": 0.18}` to the right of the table, for assumptions used in formulas (`$H$1`).
- Custom Excel number formats (for example `#,##0 "FCFA"`) in addition to the named formats, and ISO dates (`2026-12-13`) converted to real dates when a column has no format.
- Chart aliases: `series` for `valeurs`, `titre_x` and `titre_y` for the axis titles.

Before delivery the workbook is recalculated with LibreOffice (`core/recalcul_excel.py`). Formula errors are returned as `Attention` lines so the AI corrects them and calls the tool again, and the computed values are returned as `Valeurs calculées`. Partial parts of a large workbook are not recalculated. See also [Excel and LaTeX generation](GENERATION_EXCEL_LATEX.md).

## Defined names, comments and sheet protection (20 December 2026)

Three more keys go inside each sheet object, next to `totaux` and `cellules`:

- `noms`: `{"TauxTVA": "H1"}` gives a workbook name to a cell, a range (`"B2:B9"`) or every data row of a column (give its header; the totals row is left out). Formulas then read `=B2*TauxTVA` or `=SUM(Ventes)`. A name has no space and must not look like a cell address (`A1`, `TVA2026`) or an R1C1 reference; names are unique in the workbook whatever their case, and the first one wins. A cell address always wins over a column header with the same text.
- `commentaires`: `{"B1": "Excluding tax"}` attaches a note to a cell (1000 characters at most, 100 notes per sheet).
- `protection`: `true` locks the whole sheet, or `{"cellules_modifiables": ["H1", "B2:B9"], "colonnes_modifiables": ["Status"]}` leaves those cells free. There is no password, so the protection prevents a slip, it does not hide anything. Filtering, sorting and column widths stay allowed. Assumption cells (`cellules`) are locked like the others: list them in `cellules_modifiables`.

In a workbook built over several calls, names and comments are merged and free cells are added up; a sheet that was protected stays protected.

## Workbook consistency check (31 December 2026)

A formula can be wrong without raising any error. `core/coherence_excel.py` reads the finished workbook, with no model call, and reports to the model: a total that leaves out rows next to its range, a formula built differently from the ones above and below, a reference to an empty cell inside the data, and a total typed by hand. These are hints, not certainties: the model checks them. It runs in `generer_excel` only, not on files made by the code runner. Setting `DOCUMENTS_COHERENCE_EXCEL=0` turns it off.

## Tests

`tests/test_generation_excel_riche.py` covers colours, formats, invalid values, formulas, charts (including scatter and area), defined names, comments, protection, continuation and the MCP tool, with no network (fake storage). `tests/test_generation_excel_avance.py` covers the colour rules, dropdown lists, tables, their continuation over several calls and the Excel visual check (with a real rendering when LibreOffice is installed).

## Formula results in files from the code runner (15 December 2026)

The code runner (openpyxl, pandas) writes formulas without their results, so the Classinus reader showed empty cells (Average, Rank, Mention) and charts without values. Before a `.xlsx` file from the code runner gets its link (`download_files`, single file or ZIP), `core/recalcul_excel.py` (`completer_resultats`) recalculates it with LibreOffice and stores the results next to the formulas. The link therefore always points to a complete file, also when it is downloaded and opened in Excel. It takes about one second and never blocks the chat answer: it runs inside the tool call that publishes the file. If LibreOffice is missing, the file is too large (5 MB), the recalculation fails or formulas would be lost, the original file is published unchanged.
