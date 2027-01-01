---
name: "PDF Documents"
description: "Official Classinus method for creating a PDF or changing an existing one: merge, split, rotate, watermark, fill a form, protect, extract tables. Read before producing or modifying a PDF. To only read a PDF, use PDF Reading."
---

# PDF files

Use this skill when the user wants a PDF created, or an existing PDF changed. If they only want to read or understand a PDF, use the PDF Reading skill. If they only need text to read in the reply, do not create a file.

[English version] · [Français](SKILL.fr.md)

## 1. Two tools that work together

**Rule.** A new document ALWAYS starts from `generer_document` (or `generer_document_long`), with its style versions. The code sandbox only helps, for a drawing or a precise page the generator really cannot make (electrical diagram, floor plan, custom figure, layout to the millimetre). Never build the whole document with code, and do not use code for what the generator can do.

**Putting a drawing or a page into the document.** Draw it in the workspace as a high resolution PNG, in the same style as the document (black and white by default). Check it with `voir_image`, export it with `download_files` and `path`, then put its link in the generator content with `![caption](link)` (with `\newpage` before and after for a full page). On a document already created, add it with `modifier_document_conversation` and `brouillon_inserer` on the chosen version. It then stays in the draft, so later edits keep it.

**Touching up the finished file.** Only when an image is not enough (watermark, password, form): import the PDF with `importer_fichier`, change it, export it with `download_files` and `path`. Do this last, then always continue from the new link.


1. A new document (title, headings, lists, tables, code blocks, LaTeX formulas, images, optional cover page and table of contents): use the `generer_document` tool with a title, Markdown content in black and white by default (one discreet colour only when the subject or the person calls for it, `aplat: true` only for requested large blocks). A long document is written in several calls (`suite_a_venir` and `suite_du_document`); beyond about 15 pages or for an exact page count, use `generer_document_long` with `format="pdf"` (you write the plan, the server writes and counts the pages). The tool also handles `orientation`, `marges_cm`, boxed blocks (`:::info`...), columns (`:::colonnes 2`) and charts (a line `:::graphique colonnes Title`, or `barres`, `ligne`, `camembert`, then a table of numbers, then `:::`; never invented figures). It returns the public link of the PDF, and the file is also saved in the user's library. This is the fastest path.
2. Merge, split, rotate pages or fill a standard form on PDFs the user attached: use the dedicated tools, no sandbox needed. `fusionner_pdf` (2 to 20 PDFs, in the order given), `decouper_pdf` (page ranges such as `["1-3", "4-6"]`, or every N pages), `tourner_pages_pdf` (90, 180 or 270 degrees, all pages or some), `remplir_formulaire_pdf` (call it without values first to list the fields, then again with the values the user gave). Each returns a new file and leaves the original intact. A password protected PDF cannot be opened by these tools.
3. What the tools cannot do on a file (watermark, password protection, OCR, non-Latin scripts, a form the tool cannot fill): use the code sandbox, from section 2.

**Visual language.** Choose the `langage` of the document yourself, for the subject and the audience, and vary it from one document to the next: it changes the STRUCTURE of the page (headings, cover page, tables, quotes, running header), not only the colors. `classique` (rule under the headings, original cover page, thin-line tables (the original look)), `editorial` (rule above headings, centered title, centered cover, very light tables, no header rule), `moderne` (headings on a colored band, title band, banded cover, tables with a filled header), `entreprise` (vertical bar before headings, left-aligned cover, tables with a filled header), `magazine` (underlined headings, title band, left cover, grid tables, quotes on a tinted background), `epure` (no ornament on headings, centered cover, very light tables), `vivant` (bar before headings, centered title, framed cover, filled table headers, tinted quotes), `solennel` (centered headings, framed cover, grid tables). Without a choice, the server picks one from the title. A continuation keeps the language of the beginning, and each version of `autres_versions` takes a different language unless it names one. Even for a very particular style, the document starts from the generator, and code only makes the elements it lacks.

**Visual check and several versions.** After each build, the server looks at the real rendering of the pages. A line "Attention: Le contrôle visuel du rendu signale ..." means content touches the edge, a page is empty, or the last page holds almost nothing: fix the content and call the tool again, only once; if the same problem comes back, deliver the file and tell the person. Several versions, always: propose clearly different styles in `autres_versions`, with another font; whatever is missing is filled in by the server. For a document written over several calls, only the beginning gets versions: present them, wait for the choice, then write the rest from the chosen link. Copy each link in full. Present the versions with their links and ask which one the person prefers. For the right structure of a CV, an internship report, an exam or a quote, read the Document Templates skill.

## 2. Prepare the sandbox

Use the `gerer_execution_code` tool. If it is not available, request the `execution_code` category with `demander_outils`.

The sandbox usually has these libraries and programs already: install nothing and ask for no network access before checking.

1. Check the libraries in one command: `python -c "import pypdf, reportlab, pdfplumber; print('ok')"`.
2. If something is missing: `pip install pypdf reportlab pdfplumber`. If installation fails because there is no network, use the `network` action, then `demander_acces_reseau` for `pypi.org`. If pip refuses because the environment is managed, create a virtual environment: `python -m venv /home/user/venv`, then use `/home/user/venv/bin/pip`.
3. Check the optional programs: `which qpdf pdftotext pdftoppm tesseract ocrmypdf`. Never assume one is installed. Only use what you found, and never claim a feature (OCR, page rendering) that you could not run.
4. Limits, by default: a command stops after 3 minutes (use `run_background` then `command_status` for longer work), `run_command` accepts 10,000 characters, a file or script must not exceed 10 MB. For long content, never write it as JSON: one unescaped quote breaks the whole file and costs many steps to find. Write it as plain Python instead (a `contenu.py` file of lists and strings, one file per chapter or section of about 8,000 characters at most, created with `write_file`) and keep the script that builds the PDF short. If a data file fails to load, read the error message once, fix that exact spot with `edit_file`, and if it still fails, rewrite the whole faulty section with `write_file` instead of searching further. Never spend more than two steps diagnosing a broken data file.
5. If nothing works, explain why and deliver the generator document and say what is missing.

## 3. Work from a copy

Copy the attached file into the sandbox with `importer_fichier`, using the real `url_fichier` link shown after the attachment (never invent one). Never overwrite the original: save the result under a new name.

## 4. Common operations

- **New designed PDF**: reportlab Platypus (`SimpleDocTemplate`, `Paragraph`, `Table`) with `pagesize=A4` and 2 cm margins. The built-in fonts cover Western European accents but not other scripts (Arabic, or Bambara letters such as ɛ ɔ ɲ ŋ). For those, look for a TTF font on the system (`fc-list`) and register it with `pdfmetrics.registerFont`. If none exists, tell the user.
- **Merge**: `PdfWriter`, then `append` each file in the order the user gave.
- **Split or extract pages**: one output file per page range requested.
- **Rotate**: `page.rotate(90)` on the pages concerned only.
- **Watermark**: build a one-page PDF with reportlab, then `page.merge_page(...)` on every page.
- **Fill a form**: list the fields first with `reader.get_fields()` and show them to the user. Fill only the fields for which they gave a value, then call `writer.set_need_appearances_writer(True)` so the values display.
- **Extract text or tables**: `pdfplumber` (`extract_text`, `extract_tables`). Tables from a scan will not work without OCR.
- **Protect with a password**: `writer.encrypt(...)`. Ask the user for the password. Never invent one.
- **Scanned PDF (no text layer)**: OCR only if `tesseract` or `ocrmypdf` was found. If the user only needs to read it, `lire_document_conversation` can read scanned pages by text recognition when asked.

## 5. Verify before delivery

Reopen the output with pypdf: page count, page size, text of the first page, and the filled fields for a form. For a merge, check that the total page count equals the sum of the inputs. You cannot see the rendered pages unless you really rendered them, so say so when you did not.

## 6. Deliver

Use the `download_files` action with the path to this file only. If it exceeds the download size limit, say so instead of providing a truncated file.

Finish with one sentence describing the result (pages, what changed) and your choices.

## Images

Only when images would really help (not for a contract, a letter, a plain report, figures). When you judge that images are relevant, add them yourself, without asking; if the person does not want any, add none. They must be free to reuse: search with `rechercher_image`, which also returns protected images from the web, and keep only results that really fit and whose source page is a free image bank or collection (Wikimedia Commons, Pixabay, Pexels, Unsplash, NASA, Library of Congress) or states an open licence. Credit the author when the licence requires it. If nothing relevant comes out, use a free image site (the Interface design skill gives examples: that list is only an example, any other free and legal site that fits is possible). Check first that the site is reachable (`network` action): the example sites normally already are, so use them directly. Only for a site that is not reachable, say in the chat which one you would like to use, then call `demander_acces_reseau`. Download each chosen image into the workspace (under 2 MB), open it with `voir_image`, and keep only those that match what the slide or section says. Never use `generer_image` for a serious document: its quality is poor, so keep it for light, playful content.

**Drawings.** For every new document where pictures have a place, also search drawings with `rechercher_image` and `dessin=true`, without being asked, and use those that fit (free to reuse, no credit needed unless the result gives one). They are SVG files: the Word, PDF and PowerPoint generators accept their URL as is; in the code sandbox, convert them to PNG first.

## Look at the result before delivering

You do not see pixels yourself, so an image can be cut off, too small or badly placed without you knowing. After generating the file, and whenever it contains images, call `gerer_execution_code` with `action: "voir_image"` and `url_fichier` set to the link returned by the generation tool (or `path` for a PDF built in the sandbox, which is the usual case for a PDF). `page` picks the page or slide (from 1). The answer is the real rendering plus a written analysis that tells, for the image on that page, whether it is whole or cut at an edge and how much of the page it takes. Look at every page or slide that has an image (at least the first one of each kind, and always the ones the user will notice). Fix what is wrong, then generate again and look again: an image cut at an edge needs a different size or position in your code; an image under about a quarter of the page width is too small, so enlarge it, or drop the image if it cannot be read at that size. Never say the document is ready before you have looked at its images.
