---
name: "Word Documents"
description: "Official Classinus method for creating or editing a polished Word document (.docx): headings, lists, tables, pagination, and A4 layout. Read before producing a .docx file."
---

# Word documents (.docx)

Use this skill when the user wants a Word document created or modified. If they only need text to read in the reply, do not create a file.

[English version] · [Français](SKILL.fr.md)

## 1. Create a new document: use generer_document_word

This is the normal way to create a Word document. No sandbox and no installation are needed. Choose colors and fonts that suit the content, no theme is imposed. It handles headings, lists, tables, LaTeX formulas as real Word equations, images from public URLs, a cover page, a clickable table of contents, A4 pages with page numbers, and long documents built over several calls. For a document of more than about 1500 words, call it first with the title, the options and the first sections (`suite_a_venir=true`), then again with `suite_du_document` set to the returned URL, as many times as needed, and set `suite_a_venir=false` only on the last call.

Use the sandbox (section 2) only for something the tool cannot do (a template or a Word file provided by the user, custom headers and footers, free layout).

## 2. Writing rules, and the sandbox when needed

Write in the user's language, with real headings (never a bold paragraph that imitates a heading), real lists and tables, and one idea per section.

In the sandbox (`gerer_execution_code`):

1. Check the library: `python -c "import docx; print(docx.__version__ if hasattr(docx, '__version__') else 'ok')"`.
2. If it is missing, install it: `pip install python-docx`. If installation fails because there is no network, call the network action, then use `demander_acces_reseau` for `pypi.org` if needed. If pip refuses because the environment is managed, create a virtual environment: `python -m venv /home/user/venv`, then `/home/user/venv/bin/pip install python-docx`.

Limits: each command may run for at most 3 minutes; `run_command` accepts up to 10,000 characters; a file or script must not exceed 1 MB. For a long document, never write the content as JSON: one unescaped quote breaks the whole file and costs many steps to find. Write the content as plain Python instead (a `contenu.py` file of lists and strings, one file per chapter or section of about 8,000 characters at most, created with `write_file`) and keep the script that builds the document short. If a data file fails to load, read the error message once, fix that exact spot with `edit_file`, and if it still fails, rewrite the whole faulty section with `write_file` instead of searching further. Never spend more than two steps diagnosing a broken data file.

Install everything in one single command at the start (for example `pip install python-docx reportlab`), not one library per step. If the user also wants a PDF, build both files from the same content in the same script: LibreOffice is usually missing, so do not search for a Word to PDF converter and use reportlab directly.

- Use A4 pages with 2.5 cm margins: `section.page_width = Mm(210)`, `section.page_height = Mm(297)`, and margins set with `Cm(2.5)`. python-docx defaults to Letter.
- Set the body font once through the Normal style (for example, Calibri 11), never run by run.
- Use real heading styles: `doc.add_heading(text, level=1)` for levels 1, 2, and 3. Never imitate a heading with a bold paragraph, or the table of contents and navigation will not work.
- Use the `List Bullet` and `List Number` styles for lists. Never type bullet symbols or numbering manually (`•`, `-`, `1.`).
- Tables: use `doc.add_table(rows, cols)` with the `Table Grid` style, a bold first row, fixed column widths, left-aligned text, and right-aligned numbers.
- Spacing: set `paragraph_format.space_after` on the style. Never use empty paragraphs for spacing. Insert a page break only when intended with `doc.add_page_break()`.
- Images: use `doc.add_picture(path, width=Cm(14))` at most, never wider than the text area.
- Page numbers: add a PAGE field in the footer (XML element `w:fldSimple` with `w:instr="PAGE"`), centered.
- Language: write the document in the user's language, using that language's typography.

## 3. Modify an existing document

Choose the simplest method that fits:

- For a simple change (replace a text, add or delete a paragraph, add a heading or a table), call `modifier_document_conversation` with the real `url_fichier` link. No sandbox is needed and the original stays unchanged. Read the file first with `lire_document_conversation` to know its exact content.
- For anything that needs fine control (styles, page layout, images, headers and footers), follow the sandbox steps below.

1. Copy the attached file into the sandbox with `importer_fichier` (use the real `url_fichier` link shown after the attachment; never invent one).
2. Open it with `Document(path)` and change only what was requested. Preserve existing styles, headers, and footers.
3. Save under a new name. Leave the original unchanged.

## 4. Verify before delivery (sandbox only)

You cannot inspect the visual layout in this sandbox, so verify the content instead. Reopen the generated file and list all headings with their levels, the number of tables and images, and any empty paragraphs or headings without text.

Proofread the text. Be transparent if you could not visually inspect the page layout.

## 5. Deliver

With the tool, give the returned link. From the sandbox, use the `download_files` action with the path to this file only. The file receives its own link. If it exceeds the download size limit, say so instead of providing a truncated file.

Finish with one sentence describing the document content and your choices (format and fonts).
