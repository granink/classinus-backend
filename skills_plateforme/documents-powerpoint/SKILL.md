---
name: "PowerPoint Presentations"
description: "Official Classinus method for creating or editing a readable PowerPoint presentation (.pptx): 16:9 format, one idea per slide, native charts, and speaker notes. Read before producing a .pptx file."
---

# PowerPoint presentations (.pptx)

Use this skill when the user wants a PowerPoint file created or modified. If they only need a presentation outline to read in the reply, do not create a file.

[English version] · [Français](SKILL.fr.md)

## 1. Create a new presentation: use generer_document_powerpoint

This is the normal way to create a deck. No sandbox and no installation are needed. Choose colors that suit the content, no palette is imposed. It handles the agenda slide, formulas, images from public URLs, tables, native charts and speaker notes, and it splits whatever does not fit across slides. For a deck of up to about 40 slides, call it once with the first 10 to 15 slides, then again with `url_presentation` set to the returned URL, as many times as needed. For a very long deck (more than about 40 slides, or an exact slide count): use `generer_document_long` with `format: "powerpoint"`. You only write the plan, a list of sections `{titre, pages, consigne}` where `pages` is the number of slides of the section (100 slides = for example 10 sections of 10), plus a `brief` and the colors; the server writes the slides section by section, counts the real slides of the file and adds content if slides are missing. Each call works about 3 minutes and returns the progress: call it again immediately with `reprise_id` until it returns the link, and never claim the slide count was met if the answer says otherwise.

Choose the form of each slide from its idea, before writing it: values that are compared or change over time go into `graphique`, one or a few important numbers into `chiffres`, ordered steps or a loop into `schema`, several items compared on several criteria into `tableau`, two or three options side by side into `colonnes`, one strong sentence into `citation`. Use bullets only when none of these fits, and never invent a number to get a chart.

**Illustrate what can be seen.** For nature, science, geography, the human body or a lesson for children, at least one slide carries `"svg"`: your own SVG drawing, as in the chat, placed as a vector image. The `"dessin"` key (editable shapes) is for when the person wants to move each element. A diagram made of boxes does not replace this drawing: for a natural cycle, draw the scene. When the person asks for a file, the illustration goes INSIDE the file: do not add an animation block in the chat unless they ask for it.

**Images and drawings are independent.** A presentation can have both, only images or only drawings: neither replaces nor excludes the other, and if the person wants only one, use only that one. One slide takes two images (or an image and a drawing): with `images`, they are placed side by side without overlapping. If each looks better large (details, text inside the drawing, different subjects), give each its own slide.

**Images.** For a subject that can be seen, search for free-to-reuse images with `rechercher_image` before creating the file (see Images below) and place them with `image` on several slides, including the first one, without asking, unless the person does not want any.

Vary the layouts: a slide can have `colonnes` (2 or 3), `chiffres` (key figures with `valeur` and `libelle`) or `citation`, instead of bullets everywhere. Long text goes into two columns before spilling onto more slides, a table fills the page, and a formula with a fraction or sum inside a sentence is drawn. Images come from a public address or an embedded `data:image/png;base64,...` image. Each image can take settings you choose according to the request: `position` (`gauche`, `droite`, `haut`, `bas`, `centre`, `plein`), `taille` (percentage of the slide), `cadrage` (`remplir` crops the image to fill its area, `entiere` keeps it whole with margins) and `texte_dessus` (a sentence placed on the image over a veil; in full-bleed the title goes there too). Without settings, the image is placed as usual. Six decors (`bande`, `cercles`, `filet`, `angle`, `pastilles`, `double`), twelve title fonts and seven body fonts (`police_corps`). For a sequence of steps or a loop, use `schema` (`type` `processus` or `cycle`, and `etapes`): real shapes joined by real arrows, 2 to 8 steps per slide, editable in PowerPoint; prefer it to the sandbox for process and cycle diagrams. Use movement sparingly: `transition` (`fondu`, `poussee` or `balayage`) for the whole deck, a slide's own `transition` (or `aucune`), `animation: "puces"` on a slide whose bullets the speaker will comment one by one, and `animation: "etapes"` on a diagram slide so its steps appear one per click (every part of a diagram cut over several slides). Add none of this when the person did not ask for movement and is not presenting live.

**Visual language.** Colors and fonts are yours to choose, and so is the `langage` of the deck: it changes the STRUCTURE of the slides (cover, header of each page, cards, bullets, diagram shapes, decor, background), not only the colors. Choose it for the subject and the audience and vary it from one deck to the next: `classique` (title on the left with a rule under it, side-stripe cards, round bullets (the original look)), `editorial` (centered cover between two rules, titles without a rule but with a small square, outlined cards, dashes), `moderne` (a wide color band behind every title, two-panel cover, rounded cards, a thin rule at the foot), `entreprise` (a vertical bar before the title, a colored strip on the left edge, wide-band cover, square bullets), `magazine` (title on a tab stuck to the edge, cover with the title low under a band, tinted background, arrow bullets), `epure` (very airy: framed cover, titles without ornament, plain outlined cards, thin dashes), `vivant` (centered titles with a short rule, colored corner, tinted background, rounded cards, centered cover), `solennel` (a thin frame around every page, centered titles, framed cover, diamond bullets), `rapport` (for a review or study: serif type, thin rules between rows, a `camembert` chart drawn as a doughnut, large step numbers, no cards; a title may state an idea, but never a conclusion that a figure does not prove). Without a choice, the server picks one from the title. A continuation (`url_presentation`) keeps the language of the beginning, and each version of `autres_versions` takes a different language unless it names one. Free mode: only when the person, after a first delivery, asks for even more variety or a very particular style that these languages cannot give (free positions, tailor-made shapes), build the file yourself in the sandbox (section 2). Never start there.

**Drawn cover, from the first call.** For every new deck without a user template, send `couverture_dessin` (full-page SVG `svg`, small `motif`, position of the texts) in the same call as the slides, so the first page is your own drawing. A drawn cover often has defects: always look at slide 1 carefully before saying the deck is ready (title or subtitle over a shape or hard to read, text cut, too small or misplaced, shape overflowing or placed at random, drawing unrelated to the subject). Fix `couverture_dessin` and build again; if the defect remains after one fix, deliver and say so.

**Visual check and several versions.** After each build, the server looks at the real rendering of the pages. A line "Attention: Le contrôle visuel du rendu signale ..." means content touches the edge, a page is empty, or the last page holds almost nothing. After the link, the answer also asks you to look at the real pages yourself with `voir_image` (unreadable text, overlapping elements, cut image, formula left as code); do it before saying the deck is ready, then fix the content and call the tool again, only once; if the same problem comes back, deliver the file and tell the person. Several versions, always: propose clearly different styles in `autres_versions`, with their colors and another font; whatever is missing is filled in by the server. For a document written over several calls, only the beginning gets versions: present them, wait for the choice, then write the rest from the chosen link. Copy each link in full. Present the versions with their links and ask which one the person prefers. For the right structure of a CV, an internship report, an exam or a quote, read the Document Templates skill.
When a continuation will follow, set `partie_intermediaire=true`: no preview, no check and no other versions for that part. Set it to false or omit it on the last call.

**Real theme and user template.** The deck carries a real PowerPoint theme and real layouts (cover, section, content), so changing the theme in PowerPoint restyles every slide and a slide added by hand matches. If the user attached their own template (.pptx or .potx), pass its real link as `url_modele` on the first call: the deck is built on its colors, fonts and layouts, and you leave `couleurs`, `decor` and the fonts empty unless asked. Other versions are not made with a template.

Use the sandbox (section 2) only for something the tool cannot do (free positioning of shapes, a diagram other than a process or a cycle).

## 2. Writing rules, and the sandbox when needed

- One idea per slide. The title should state the conclusion (eight words maximum), not just the topic. Keep body text to about 30 words; use three to five short bullets or one visual.
- Include one slide per idea and a conclusion with next steps. Do not add an empty "Thank you" slide.
- Use images only when provided by the user or when they support the content (see Images below). Add speaker notes when useful.

In the sandbox (`gerer_execution_code`): check `python -c "import pptx"` and, if missing, `pip install python-pptx` (ask for network access to `pypi.org` if needed). Use 16:9 (`Inches(13.333)` by `Inches(7.5)`), the blank layout, one palette and one font, titles 32 to 40 pt and body 18 to 24 pt, never below 14 pt, and native charts (`CategoryChartData`). A command may run for at most 3 minutes, `run_command` accepts 10,000 characters and a file must not exceed 10 MB, images included.

## 3. Modify an existing presentation

Never recreate an existing file to modify it, unless the person asks you to redo it. If a tool cannot make the change, do it on the same file in the sandbox. To move a slide, reorder the elements of `prs.slides._sldIdLst`.

To convert a Word, Excel or PowerPoint file to PDF, or to take over an old format (.doc, .xls, .ppt), do not open the sandbox: use `modifier_document_conversation` with `{"action": "convertir_pdf"}` (alone or as the last operation) or `{"action": "convertir"}`.

Choose the simplest method that fits:

- To replace text, add or delete a slide, change notes, text formatting or background, insert an image or a chart, call `modifier_document_conversation` with the real `url_fichier` link. No sandbox is needed, the original stays unchanged and nothing else in the file changes. Read the file first with `lire_document_conversation` to know its exact content.
- Only for what this tool cannot do (theme, layouts, moving existing shapes), follow the sandbox steps below.

1. Copy the attached file into the sandbox with `importer_fichier` (use the real `url_fichier` link shown after the attachment; never invent one).
2. Open it with `Presentation(path)`, preserve its layouts and theme, and change only what was requested.
3. Save under a new name. Leave the original unchanged.

## 4. Verify before delivery (sandbox only)

The visual rendering is checked with `voir_image` (see Look at the result before delivering). For the sandbox file, also verify dimensions. Reopen the output and, for every slide, check that each shape remains inside the slide bounds (`left + width <= slide_width`, `top + height <= slide_height)). Count words and flag slides that exceed 40 words or contain an overflowing shape.

Proofread the text. Be transparent if you could not look at the rendered slides.

## 5. Deliver

With the tool, give the returned link. From the sandbox, use the `download_files` action with the path to this file only. If the file exceeds the download size limit, say so.

Finish with one sentence stating the number of slides, presentation storyline, and design choices.

## Images

Only when images would really help (not for a contract, a letter, a plain report, figures). When you judge that images are relevant, add them yourself, without asking; if the person does not want any, add none. They must be free to reuse: search with `rechercher_image`, which also returns protected images from the web, and keep only results that really fit and whose source page is a free image bank or collection (Wikimedia Commons, Pixabay, Pexels, Unsplash, NASA, Library of Congress) or states an open licence. Credit the author when the licence requires it. If nothing relevant comes out, use a free image site (the Interface design skill gives examples: that list is only an example, any other free and legal site that fits is possible). Check first that the site is reachable (`network` action): the example sites normally already are, so use them directly. Only for a site that is not reachable, say in the chat which one you would like to use, then call `demander_acces_reseau`. Download each chosen image into the workspace (under 2 MB), open it with `voir_image`, and keep only those that match what the slide or section says. Never use `generer_image` for a serious document: its quality is poor, so keep it for light, playful content.

**Drawings.** For every new document where pictures have a place, also search drawings with `rechercher_image` and `dessin=true`, without being asked, and use those that fit (free to reuse, no credit needed unless the result gives one). They are SVG files: the Word, PDF and PowerPoint generators accept their URL as is; in the code sandbox, convert them to PNG first.

## Look at the result before delivering

You do not see pixels yourself, so an image can be cut off, too small or badly placed without you knowing. After generating the file, and whenever it contains images, call `gerer_execution_code` with `action: "voir_image"` and `url_fichier` set to the link returned by the generation tool (or `path` for a file built in the sandbox). `page` picks the page or slide (from 1). The answer is the real rendering plus a written analysis that tells, for the image on that page, whether it is whole or cut at an edge and how much of the page it takes. Look at every page or slide that has an image (at least the first one of each kind, and always the ones the user will notice). Fix what is wrong, then generate again and look again: an image cut at an edge needs `cadrage: "entiere"` or a different `position`; an image under about a quarter of the page width or slide area is too small, so raise `taille`, or drop the image if it cannot be read at that size. Never say the document is ready before you have looked at its images.
