---
name: "Excel Documents"
description: "Official Classinus method for creating or editing an Excel workbook (.xlsx): multiple sheets, live formulas, number and date formats, formatting, and charts. Read before producing an .xlsx file."
---

# Excel workbooks (.xlsx)

Use this skill when the user wants an Excel workbook created or modified. For a small table that can be read directly in the reply, do not create a file.

[English version] · [Français](SKILL.fr.md)

## 1. Create a new workbook: use generer_document_excel

This is the normal way to create a new workbook. No sandbox and no installation are needed. Choose colors and a font that suit the content, no theme is imposed. It handles several sheets, live formulas (written in English with commas; French function names such as SOMME are converted), column formats (`montant`, `pourcentage`, `date`...), a totals row, assumption cells, automatic column widths, frozen headers with filters, charts (columns, bars, line, pie, scatter, area), defined names for readable formulas (`=B2*VATRate`), cell comments, sheet protection without a password in the workbook colors, and printing fitted to one page width. It also does what makes a workbook feel professional: `mise_en_forme_conditionnelle` (cells that change color with their value: over or under a number, equal to a text, between two values, duplicates, empty cells, a free formula, a color gradient, data bars, or the whole row), `listes_deroulantes` (a column where the person picks from a menu, which avoids typing mistakes that break counts and totals) and `tableau` (a real Excel table whose rows, formulas and colors extend when the person adds a line below). Use them whenever the workbook will be read for decisions or filled in by someone (tracking, budget, stock, schedule): a status column gets a dropdown, a value that must stay under a limit gets a color rule, a file the person will keep adding to gets `tableau`. Prefer a color rule to painting cells by hand, because a painted color does not follow when a value changes. The exact keys are in the tool description. Numbers must be real numbers and dates real dates, never text. The formulas are recalculated before delivery: when the answer reports a formula in error, fix it and call the tool again before giving the file. For more than about 300 rows, call it first with the title, colors, formats, charts and the first rows (`suite_a_venir=true`), then again with `suite_du_classeur` set to the returned URL and only the new rows, as many times as needed, and set `suite_a_venir=false` only on the last call. If a line "Attention" follows the URL, a value was corrected or refused: check it or tell the user.

Data produced by a rule or a calculation (thousands of made-up rows, a series, a computed table) is never typed row by row: write a short Python program in the sandbox (sections below) that generates the rows and writes the totals as real formulas, with `Workbook(write_only=True)` beyond a few tens of thousands of rows. Typing hundreds of rows into tool calls is slow, costly and error-prone.

Use the sandbox (the sections below) for what the tool cannot do, and for generated data: modifying an existing workbook, merged cells, or a layout it does not offer. After a workbook is built, the server checks its printed rendering and adds an "Attention" line when cells show `###` (a column too narrow) or content touches the page edge: widen the column or reduce the content, then call the tool again.

## 2. Prepare the sandbox (for what the tool cannot do)

Use the `gerer_execution_code` tool.

1. Check the library: `python -c "import openpyxl; print(openpyxl.__version__)"`.
2. If it is missing: `pip install openpyxl`. If installation fails because there is no network, call the network action, then use `demander_acces_reseau` for `pypi.org` if needed. If pip refuses because the environment is managed, create a virtual environment: `python -m venv /home/user/venv`, then `/home/user/venv/bin/pip install openpyxl`.
3. If nothing works, explain that and offer `generer_document_excel` for what it can do (several sheets, formulas, formats, charts).

Limits: each command may run for at most 3 minutes; `run_command` accepts up to 10,000 characters; a file or script must not exceed 10 MB. For large datasets, write the data to a file with `write_file` and keep the script that reads it short.

## 3. Build the workbook

- Use one sheet per topic. Sheet names must be distinct, clear, at most 31 characters, and must not contain the forbidden characters `\ / ? * [ ] :`.
- Store numbers as actual numbers and dates as actual dates, never as text. Use formulas for calculations. For example, write `ws["D10"] = "=SUM(D2:D9)"` rather than calculating the result in Python. This keeps the workbook live when the user changes a value.
- Write formulas in English (`SUM`, `IF`, `VLOOKUP`, `SUMIF`) with commas as separators, regardless of the user's language. Excel translates them when the workbook opens.
- Formats: `cell.number_format = "#,##0.00"` for amounts, `"0.0%"` for percentages, and `"DD/MM/YYYY"` for dates.
- Use bold headers with a background color, freeze the header row (`ws.freeze_panes = "A2"`), enable filters (`ws.auto_filter.ref = ws.dimensions`), and size columns for their longest content within sensible minimum and maximum widths.
- Put starting values (rates, assumptions) in dedicated, labelled cells and refer to those cells in formulas. Never repeat a magic number across ten formulas.
- Create charts with `openpyxl.chart` (`BarChart`, `LineChart`, `PieChart`, `ScatterChart`, `AreaChart`) and `Reference` objects pointing to worksheet cells. Include a chart title and axis titles.
- Use conditional formatting, dropdown lists and tables when they are useful, as the tool does. In openpyxl: `from openpyxl.formatting.rule import CellIsRule` then `ws.conditional_formatting.add("D2:D50", CellIsRule(operator="greaterThan", formula=["$H$1"], fill=PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")))`; a dropdown with `from openpyxl.worksheet.datavalidation import DataValidation`, `dv = DataValidation(type="list", formula1='"A,B,C"', allow_blank=True)`, `ws.add_data_validation(dv)`, `dv.add("B2:B500")`; a real table with `from openpyxl.worksheet.table import Table, TableStyleInfo`, `t = Table(displayName="Tbl1", ref="A1:D50")`, `t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)`, `ws.add_table(t)`. A table needs distinct text headers, and must not be combined with `ws.auto_filter` on the same range.
- For very large datasets (tens of thousands of rows), use `Workbook(write_only=True)`.

## 4. Modify an existing workbook

Never recreate an existing file to modify it, unless the person asks you to redo it. If a tool cannot make the change, do it on the same file in the sandbox.

To convert a Word, Excel or PowerPoint file to PDF, or to take over an old format (.doc, .xls, .ppt), do not open the sandbox: use `modifier_document_conversation` with `{"action": "convertir_pdf"}` (alone or as the last operation) or `{"action": "convertir"}`.

Choose the simplest method that fits:

- To change cells, rows, columns or sheets, format them (colours, bold, number format, borders, width), insert an image or a chart, call `modifier_document_conversation` with the real `url_fichier` link. No sandbox is needed, the original stays unchanged and nothing else in the file changes. Read the file first with `lire_document_conversation` to know its exact content.
- Only for what this tool cannot do (conditional formatting, merging cells, sorting), follow the sandbox steps below.

1. Copy the attached file into the sandbox with `importer_fichier` (use the real `url_fichier` link shown after the attachment; never invent one).
2. Open it with `load_workbook(path)` to modify it. If you only need to read calculated values, use `load_workbook(path, data_only=True)` and NEVER save that workbook: doing so would remove its formulas.
3. Save under a new name. Leave the original unchanged.

## Images in a workbook

Only when images would really help (a product catalogue, record cards, an illustrated inventory; not a budget or a table of figures). When you judge that images are relevant, add them yourself, without asking; if the person does not want any, add none. They must be free to reuse: search with `rechercher_image`, which also returns protected images from the web, and keep only results that really fit and whose source page is a free image bank or collection (Wikimedia Commons, Pixabay, Pexels, Unsplash, NASA, Library of Congress) or states an open licence. Credit the author when the licence requires it. If nothing relevant comes out, use a free image site (the Interface design skill gives examples). Check first that the site is reachable (`network` action); only for a site that is not reachable, say in the chat which one you want to use, then call `demander_acces_reseau`. Download each chosen image into the workspace (under 2 MB), open it with `voir_image`, then insert it with `openpyxl.drawing.image.Image` and `ws.add_image`, sized to its cell (enlarge the row and column so it covers no data).

**Drawings.** For every new document where pictures have a place, also search drawings with `rechercher_image` and `dessin=true`, without being asked, and use those that fit (free to reuse, no credit needed unless the result gives one). They are SVG files: the Word, PDF and PowerPoint generators accept their URL as is; in the code sandbox, convert them to PNG first.

## 5. Verify before delivery

openpyxl does not calculate formulas, and there is no spreadsheet application in this sandbox, so you cannot see the calculated results here.

Verify the workbook structurally: reopen it, list the sheets and their dimensions, and check that each formula refers to existing, populated ranges. Avoid common errors such as unguarded division by zero (`=IF(B2=0,0,A2/B2)`), shifted ranges, or references to renamed sheets.

Be transparent with the user: values will be calculated when the file is opened in Excel.

If the workbook has charts or images, look at the result with `gerer_execution_code`, `action: "voir_image"`, `url_fichier` set to the link of the workbook (or `path`), `page` for the printed page: check that a chart or image is whole, readable and not hidden behind cells, and fix it before delivering.

## 6. Deliver

Use the `download_files` action with the path to this file only. If the file exceeds the download size limit, say so.

Finish with one sentence describing the sheets, what each contains, and the assumptions you made.
