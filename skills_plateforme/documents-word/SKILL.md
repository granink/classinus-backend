---
name: "Word Documents"
description: "Official Classinus method for creating or editing a polished Word document (.docx): headings, lists, tables, pagination, and A4 layout. Read before producing a .docx file."
---

# Word documents (.docx)

Use this skill when the user wants a Word document created or modified. If they only need text to read in the reply, do not create a file.

[English version] · [Français](SKILL.fr.md)

## 1. The rule: you design the document

Classinus imposes no layout, structure, font or color. You decide them from the subject, the reader and the use of the document, with your own judgment as a designer. There is no house template to reproduce: two documents, like two AI models, should be able to give clearly different results. Classinus only gives you good practices, examples and what to avoid.

Build the file yourself in the sandbox (`gerer_execution_code`), with `python-docx` or the Node `docx` library, going down to Word XML when needed. Before writing code, decide in a few lines who will read it, what for, and which visual direction you take. Do not keep the library's default look, and do not reach by reflex for the layout you would use for any subject.

`generer_document_word` stays available in three cases: the sandbox does not work, the person asks for that quick template, or a document started with that tool must be continued. Beyond about 15 pages or for an exact page count, use `generer_document_long`.

## 2. Good practices

**The first page decides everything.** It must look like professional work, even seen on its own.
- An obvious hierarchy: in one second the reader knows what the document is, then who it is from and when.
- A deliberate composition that uses the whole page: clean alignments, grouped blocks, white space placed on purpose. A title and three lines floating in white is not a composition.
- A visible intent, whatever it is: restrained or bold, dense or airy. It holds from start to finish.
- Not every document needs a cover page. A letter, a resume, an exam or a memo starts straight with its content, with a careful header.

**Throughout the document.**
- Real heading styles, real lists, real tables, so the table of contents and navigation work.
- Choices that agree with each other (sizes, fonts available in Word, colors, spacing set on the styles) and text that is always readable.
- Tables with fixed widths, cell padding, a repeating header row and right aligned numbers.
- A4 unless asked or customary otherwise, page numbers, never a heading alone at the bottom of a page.

**Examples of judgment.** They are about quality, never a layout to reuse.
- Weak: the title centered a third of the way down, author and date centered below, the rest empty. Strong: every element has a place explained by the subject and the reader.
- Weak: the same cover for a chemistry report, a fashion portfolio and a contract. Strong: the field can be guessed before reading.
- Weak: ornaments added to look nice. Strong: every shape or color helps reading or orientation.

Before writing code, picture at least three truly different directions, drop the first one that came to mind if you would use it for any subject, and keep the one that serves this document best.

## 3. Never do this

**Signs of AI written text.** Em dashes and double hyphens, decorative emojis, hollow phrases ("In an ever changing world", "It is important to note"), everything in threes, bold scattered everywhere, bullet lists where a sentence is enough, headings all cast from the same mould, an introduction that announces without saying anything, a conclusion that repeats.

**Anything false.** No invented name, figure, date, quote or reference. Ask for what is missing, or mark it clearly as "[to complete]".

**Layout faults.** The library's default blue headings, empty paragraphs used as spacing, hand typed bullets, visible Markdown marks, centered body text, a rainbow of colors, an overflowing table, a nearly empty page by accident, a heading cut off from its text.

## 4. Look before delivering

Save the .docx in the workspace, then call `gerer_execution_code` with `action: "voir_image"` and `path` set to that file: the first page, then a middle page. Judge the first page harshly: would you hand it to a client as is? If not, fix it and look again. If rendering is impossible, say the layout was not checked.

Technically: `python-docx` creates Letter pages by default (set A4 with `Mm(210)` and `Mm(297)`), the page number is a PAGE field (`w:fldSimple`), a command lasts 3 minutes at most and long content goes into several files. If the library is missing, install it with pip, after `demander_acces_reseau` for pypi.org if the network is closed.

## 5. Deliver

`download_files` with `path` set to the single .docx file: it gets its own link. End with one sentence on what the document contains and what the person should check.

## 6. Edit an existing document

Choose the simplest method that fits:

- For a simple change (replace a text, add or delete a paragraph, add a heading or a table), call `modifier_document_conversation` with the real `url_fichier` link. No sandbox is needed and the original stays unchanged. Read the file first with `lire_document_conversation` to know its exact content.
- For anything that needs fine control (styles, page layout, images, headers and footers), follow the steps below.

1. Copy the attached file into the sandbox with `importer_fichier` (use the real `url_fichier` link shown after the attachment; never invent one).
2. Open it with `Document(path)` and change only what was requested. Preserve existing styles, headers, and footers.
3. Save under a new name. Leave the original unchanged.

## Images

Only when images would really help (not for a contract, a letter, a plain report, figures). Before writing, ask the user in one short sentence of your own whether they want pictures; do not add any without a yes. If yes, find them with `rechercher_image` and keep only results that really fit. If nothing relevant comes out, use a free image site (the Interface design skill gives examples: that list is only an example, any other free and legal site that fits is possible). Check first that the site is reachable (`network` action): the example sites normally already are, so use them directly. Only for a site that is not reachable, say in the chat which one you would like to use, then call `demander_acces_reseau`. Download each chosen image into the workspace (under 1 MB), open it with `voir_image`, and keep only those that match what the slide or section says. Never use `generer_image` for a serious document: its quality is poor, so keep it for light, playful content.

## Look at the result before delivering

You do not see pixels yourself, so an image can be cut off, too small or badly placed without you knowing. After generating the file, and whenever it contains images, call `gerer_execution_code` with `action: "voir_image"` and `url_fichier` set to the link returned by the generation tool (or `path` for a file built in the sandbox). `page` picks the page or slide (from 1). The answer is the real rendering plus a written analysis that tells, for the image on that page, whether it is whole or cut at an edge and how much of the page it takes. Look at every page or slide that has an image (at least the first one of each kind, and always the ones the user will notice). Fix what is wrong, then generate again and look again: an image cut at an edge needs `cadrage: "entiere"` or a different `position`; an image under about a quarter of the page width or slide area is too small, so raise `taille`, or drop the image if it cannot be read at that size. Never say the document is ready before you have looked at its images. For a document with columns, numbered equations or a header, look at the first page and a page in the middle in the same way.
