---
name: "Word Documents"
description: "Official Classinus method for creating or editing a polished Word document (.docx): headings, lists, tables, pagination, and A4 layout. Read before producing a .docx file."
---

# Word documents (.docx)

Use this skill when the user wants a Word document created or modified. If they only need text to read in the reply, do not create a file.

[English version] · [Français](SKILL.fr.md)

## 1. Create a new document: use generer_document_word

This is the normal way to create a Word document. No sandbox and no installation are needed. Documents are black and white by default: add one discreet colour only when the subject calls for it or the person asks, and `aplat: true` in the colours only when they want large colour blocks. Choose the font to suit the content. It handles headings, lists, tables, LaTeX formulas as real Word equations, images from public URLs, a cover page, a clickable table of contents, A4 pages with page numbers, and long documents built over several calls. For a document of more than about 1500 words, call it first with the title, the options and the first sections (`suite_a_venir=true`), then again with `suite_du_document` set to the returned URL, as many times as needed, and set `suite_a_venir=false` only on the last call.

**Very long documents (more than about 15 pages, an exact page count, a book, a full course, a thesis): use `generer_document_long`.** You only write the plan: a list of chapters `{titre, pages, consigne}` whose pages add up to the requested total (100 pages = for example 12 chapters of about 8 pages), plus a `brief` (audience, tone, constraints). The server writes the chapters one by one, counts the real pages of the file, adds content if pages are missing, and assembles the Word, PDF or Markdown file. Each call works about 3 minutes and returns the progress ("4 chapters out of 12"): call it again immediately with `reprise_id` until it returns the link. Warn the user in one sentence that it takes several minutes. If the answer says the target was not reached, say so; never claim the page count was met.

**Layout the tool controls** (Word and PDF): `orientation` (portrait or paysage), `marges_cm`, `taille_police_pt`, `interligne`, `page_de_garde`, `sommaire`; and in the Markdown: `:::info`, `:::astuce`, `:::attention`, `:::danger`, `:::succes`, `:::definition`, `:::exemple` or `:::encadre 2F6FB3` for a boxed block with a colored background, `:::bandeau` for a full colored band, `:::theoreme` for a theorem, `:::colonnes 2` for multi-column text (it flows from one column to the next on its own; `|||` only forces a column change), each block closed by `:::`, and `\newpage`. Other settings: `en_tete` (text written at the top of every page except the cover page, given on the first call), `\tag{1.4}` at the end of a displayed formula to number it on the right, `formats` (`["docx", "pdf"]`) to also deliver a PDF made from the same Word file, and `exigences` (see below). If the user wants an exact number of pages in a normal document, pass `pages_demandees` on the last call: the server counts the pages and tells you what is missing.

**Charts (Word and PDF).** To compare figures or show a trend, write a line `:::graphique colonnes Chart title` (types: `colonnes` for columns, `barres` for horizontal bars, `ligne` for a line, `camembert` for a pie), then a table (first column: the categories, each following column: one series, numbers only), then a line `:::`. A Word file gets a real, editable chart; a PDF gets the chart drawn. Both have a numbered caption. A pie takes one series. Never invent figures to make a chart.

**Nothing stays as raw code.** LaTeX (`$x^2$`, `$$...$$`, `\begin{align}`, `\textbf{}`), HTML (`<br>`, `<sub>`, `<sup>`), task lists (`- [ ]`) and `==highlight==` are converted, in headings, bold text and tables as well. Write formulas in LaTeX between dollar signs, never as plain text.

**Footnotes and watermark.** For a real Word footnote, put `[^name]` in the text where the call goes and `[^name]: text of the note` on its own line (anywhere, usually at the end of the section or document). Word numbers the notes at the bottom of the page by itself, and the note text can hold bold, italic, links and formulas. One name per note; every call needs its definition, and every definition needs a call, otherwise the tool reports it. Use them for sources and references in an academic, legal or sourced document. In a PDF the same syntax gives superscript numbers with the list of notes at the end. `filigrane` (Word only) puts a word diagonally behind the text of every page, such as "Brouillon" or "Confidentiel" (40 characters at most); give it on the first call, it is kept when the document is continued; leave it empty unless the user asks for one.

**Visual language.** Choose the `langage` of the document yourself, for the subject and the audience, and vary it from one document to the next: it changes the STRUCTURE of the page (headings, cover page, tables, quotes, running header), not only the colors. `classique` (rule under the headings, thick-rule cover page, thin-line tables (the original look)), `editorial` (rule above headings, centered title, centered cover, very light tables, no header rule), `moderne` (headings on a colored band, title band, banded cover, tables with a filled header), `entreprise` (vertical bar before headings, left-aligned cover, tables with a filled header), `magazine` (underlined headings, title band, left cover, grid tables, quotes on a tinted background), `epure` (no ornament on headings, centered cover, very light tables), `vivant` (bar before headings, centered title, framed cover, filled table headers, tinted quotes), `solennel` (centered headings, framed cover, grid tables), `rapport` (for a report, review or study: designed template, solid colour cover, filled table headers). Without a choice, the server picks one from the title. A continuation keeps the language of the beginning, and each version of `autres_versions` takes a different language unless it names one. Free mode: only when the person, after a first delivery, asks for even more variety or a very particular style that these languages cannot give, build the file yourself in the sandbox. Never start there.

**Visual check and several versions.** After each build, the server looks at the real rendering of the pages. A line "Attention: Le contrôle visuel du rendu signale ..." means content touches the edge, a page is empty, or the last page holds almost nothing: fix the content and call the tool again, only once; if the same problem comes back, deliver the file and tell the person. Several versions, always: propose clearly different styles in `autres_versions`, with another font; whatever is missing is filled in by the server. For a document written over several calls, only the beginning gets versions: present them, wait for the choice, then write the rest from the chosen link. Copy each link in full. Present the versions with their links and ask which one the person prefers. For the right structure of a CV, an internship report, an exam or a quote, read the Document Templates skill.

**A precise layout or content request (journal style, course, treatise, report with figures).** When the person demands something precise, four steps:

1. Copy their requirements into `exigences` on the first call, in this form: `colonnes:2`, `pdf`, `sommaire`, `page_de_garde`, `paysage`, `en_tete`, `equations_numerotees`, `interdit:<phrase that must never appear>`. A request of another kind (for example "complete proofs") may be written out in full: the server reminds you of it without being able to check it. After the build, the server compares the file to this list. A line "Attention: La vérification de conformité à la demande signale ..." says what is missing: fix it and call the tool again, only once.
2. Calculations and simulations: run them first in the sandbox (`gerer_execution_code`), then write the real results into the document. No invented figure; the code you used may appear in a code block.
3. Write everything that was asked for: a proof is written step by step, never replaced by a pointer such as "it can be shown that". For a long document, write it in several calls or use `generer_document_long`.
4. Look at the rendering before delivering: `gerer_execution_code` with `action: "voir_image"` and `url_fichier` equal to the Word link, on the first page and then on a page in the middle. Check the columns, the formulas and the header.

Complete example, journal style: two columns, theorem, numbered equation, Word and PDF. Call with `en_tete="Short title"`, `formats=["docx", "pdf"]` and `exigences=["colonnes:2", "pdf", "en_tete", "equations_numerotees", "interdit:on peut montrer que"]`. The title and abstract stay full width before the columns; a wide table goes between two column blocks (close with `:::`, write the table, reopen with `:::colonnes 2`):

````markdown
# Résumé

Ce traité présente l'estimateur intra et son biais. Le résumé reste en pleine largeur.

| Symbole | Signification |
|---|---|
| $y_{it}$ | variable dépendante |
| $\eta_i$ | effet individuel |

:::colonnes 2

## 1. L'estimateur intra

Le texte coule seul d'une colonne à l'autre, sans rien d'autre à écrire.

:::definition
**Définition 1.1.** L'estimateur intra est celui des moindres carrés sur les écarts à la moyenne individuelle.
:::

$$\hat\beta_{FE}=\left(\sum_i \ddot X_i'\ddot X_i\right)^{-1}\sum_i \ddot X_i'\ddot y_i \tag{1.1}$$

:::theoreme
**Théorème 1.2** (consistance). Sous H1 à H3, $\hat\beta_{FE}\to\beta$ en probabilité.
:::

**Démonstration.** Étape 1 : on écrit $\hat\beta_{FE}-\beta$ comme une moyenne. Étape 2 : la loi des grands nombres donne la limite.

:::attention
**Piège.** Avec une variable dépendante retardée, le biais vaut $-1/T$.
:::

:::

## 2. Application

Pleine largeur de nouveau si besoin.
````

Use the sandbox (section 2) only to calculate or simulate before writing, and for something the tool cannot do (a template or a Word file provided by the user, free layout).

## 2. Writing rules, and the sandbox when needed

Write in the user's language, with real headings (never a bold paragraph that imitates a heading), real lists and tables, and one idea per section. In a report or a proposal, the heading of an analysis section states its conclusion ("Retention rose by 13 points" rather than "Indicators"), only when the content proves it; introduction, conclusion, appendices and imposed titles keep their names.

In the sandbox (`gerer_execution_code`):

1. Check the library: `python -c "import docx; print(docx.__version__ if hasattr(docx, '__version__') else 'ok')"`.
2. If it is missing, install it: `pip install python-docx`. If installation fails because there is no network, call the network action, then use `demander_acces_reseau` for `pypi.org` if needed. If pip refuses because the environment is managed, create a virtual environment: `python -m venv /home/user/venv`, then `/home/user/venv/bin/pip install python-docx`.

Limits: each command may run for at most 3 minutes; `run_command` accepts up to 10,000 characters; a file or script must not exceed 10 MB. For a long document, never write the content as JSON: one unescaped quote breaks the whole file and costs many steps to find. Write the content as plain Python instead (a `contenu.py` file of lists and strings, one file per chapter or section of about 8,000 characters at most, created with `write_file`) and keep the script that builds the document short. If a data file fails to load, read the error message once, fix that exact spot with `edit_file`, and if it still fails, rewrite the whole faulty section with `write_file` instead of searching further. Never spend more than two steps diagnosing a broken data file.

Install everything in one single command at the start (for example `pip install python-docx reportlab`), not one library per step. If the user also wants a PDF, build both files from the same content in the same script: if LibreOffice is there (`which soffice`), convert the Word file with `soffice --headless --convert-to pdf`, otherwise use reportlab directly.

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

Never recreate an existing file to modify it, unless the person asks you to redo it. If a tool cannot make the change, do it on the same file in the sandbox.

To convert a Word, Excel or PowerPoint file to PDF, or to take over an old format (.doc, .xls, .ppt), do not open the sandbox: use `modifier_document_conversation` with `{"action": "convertir_pdf"}` (alone or as the last operation) or `{"action": "convertir"}`.

Choose the simplest method that fits:

- To replace text, add or delete a paragraph, heading or table, change formatting (bold, colours, size, font, alignment), colour a table, insert an image or a chart, call `modifier_document_conversation` with the real `url_fichier` link. No sandbox is needed, the original stays unchanged and nothing else in the file changes. Read the file first with `lire_document_conversation` to know its exact content.
- Only for what this tool cannot do (page layout, headers and footers, moving elements), follow the sandbox steps below.

1. Copy the attached file into the sandbox with `importer_fichier` (use the real `url_fichier` link shown after the attachment; never invent one).
2. Open it with `Document(path)` and change only what was requested. Preserve existing styles, headers, and footers.
3. Save under a new name. Leave the original unchanged.

## 4. Verify before delivery (sandbox only)

You cannot inspect the visual layout in this sandbox, so verify the content instead. Reopen the generated file and list all headings with their levels, the number of tables and images, and any empty paragraphs or headings without text.

Proofread the text. Be transparent if you could not visually inspect the page layout.

## 5. Deliver

With the tool, give the returned link, and also the one on the "Version PDF" line when the answer contains one. From the sandbox, use the `download_files` action with the path to this file only. The file receives its own link. If it exceeds the download size limit, say so instead of providing a truncated file.

Finish with one sentence describing the document content and your choices (format and fonts).

## Images

Only when images would really help (not for a contract, a letter, a plain report, figures). When you judge that images are relevant, add them yourself, without asking; if the person does not want any, add none. They must be free to reuse: search with `rechercher_image`, which also returns protected images from the web, and keep only results that really fit and whose source page is a free image bank or collection (Wikimedia Commons, Pixabay, Pexels, Unsplash, NASA, Library of Congress) or states an open licence. Credit the author when the licence requires it. If nothing relevant comes out, use a free image site (the Interface design skill gives examples: that list is only an example, any other free and legal site that fits is possible). Check first that the site is reachable (`network` action): the example sites normally already are, so use them directly. Only for a site that is not reachable, say in the chat which one you would like to use, then call `demander_acces_reseau`. Download each chosen image into the workspace (under 2 MB), open it with `voir_image`, and keep only those that match what the slide or section says. Never use `generer_image` for a serious document: its quality is poor, so keep it for light, playful content.

**Drawings.** For every new document where pictures have a place, also search drawings with `rechercher_image` and `dessin=true`, without being asked, and use those that fit (free to reuse, no credit needed unless the result gives one). They are SVG files: the Word, PDF and PowerPoint generators accept their URL as is; in the code sandbox, convert them to PNG first.

## Look at the result before delivering

You do not see pixels yourself, so an image can be cut off, too small or badly placed without you knowing. After generating the file, and whenever it contains images, call `gerer_execution_code` with `action: "voir_image"` and `url_fichier` set to the link returned by the generation tool (or `path` for a file built in the sandbox). `page` picks the page or slide (from 1). The answer is the real rendering plus a written analysis that tells, for the image on that page, whether it is whole or cut at an edge and how much of the page it takes. Look at every page or slide that has an image (at least the first one of each kind, and always the ones the user will notice). Fix what is wrong, then generate again and look again: an image cut at an edge needs `cadrage: "entiere"` or a different `position`; an image under about a quarter of the page width or slide area is too small, so raise `taille`, or drop the image if it cannot be read at that size. Never say the document is ready before you have looked at its images. For a document with columns, numbered equations or a header, look at the first page and a page in the middle in the same way.
