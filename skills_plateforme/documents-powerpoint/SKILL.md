---
name: "PowerPoint Presentations"
description: "Official Classinus method for creating or editing a readable PowerPoint presentation (.pptx): 16:9 format, one idea per slide, native charts, and speaker notes. Read before producing a .pptx file."
---

# PowerPoint presentations (.pptx)

Use this skill when the user wants a PowerPoint file created or modified. If they only need a presentation outline to read in the reply, do not create a file.

[English version] · [Français](SKILL.fr.md)

## 1. Create a new presentation: use generer_document_powerpoint

This is the normal way to create a slide deck. No sandbox, no installation. You do not draw anything: you describe. Pass `titre`, `langue` and `demande`, which must hold everything the writer needs, since it does not see the conversation: topic, audience, goal, slide count, content, exact figures and their source, wanted style or colors, speaker notes, transitions or click animations. Images as public links (`images`), the person's files (`fichiers_source`), .pptx or .potx template (`url_modele`). The server draws the slides, checks them, reviews them as images and fixes them with the model the person chose; charts and tables stay editable. It takes several minutes, so tell the person. To modify, call the tool again with `url_presentation` set to the returned link and describe only the change. For a very long deck (more than about 40 slides), use `generer_document_long` with `format: "powerpoint"`.

## 2. Writing rules, and the sandbox when needed

- One idea per slide. The title should state the conclusion (eight words maximum), not just the topic. Keep body text to about 30 words; use three to five short bullets or one visual.
- Include one slide per idea and a conclusion with next steps. Do not add an empty "Thank you" slide.
- Use images only when provided by the user or when they support the content (see Images below). Add speaker notes when useful.

In the sandbox (`gerer_execution_code`): check `python -c "import pptx"` and, if missing, `pip install python-pptx` (ask for network access to `pypi.org` if needed). Use 16:9 (`Inches(13.333)` by `Inches(7.5)`), the blank layout, one palette and one font, titles 32 to 40 pt and body 18 to 24 pt, never below 14 pt, and native charts (`CategoryChartData`). A command may run for at most 3 minutes, `run_command` accepts 10,000 characters and a file must not exceed 1 MB, images included.

## 3. Modify an existing presentation

Choose the simplest method that fits:

- For a simple change (replace a text, add or delete a slide, change the speaker notes), call `modifier_document_conversation` with the real `url_fichier` link. No sandbox is needed and the original stays unchanged. Read the file first with `lire_document_conversation` to know its exact content.
- For anything that needs fine control (layouts, images, charts, positioning of shapes), follow the steps below in the sandbox.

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

Only when images would really help (not for a contract, a letter, a plain report, figures). Before writing, ask the user in one short sentence of your own whether they want pictures; do not add any without a yes. If yes, find them with `rechercher_image` and keep only results that really fit. If nothing relevant comes out, use a free image site (the Interface design skill gives examples: that list is only an example, any other free and legal site that fits is possible). Check first that the site is reachable (`network` action): the example sites normally already are, so use them directly. Only for a site that is not reachable, say in the chat which one you would like to use, then call `demander_acces_reseau`. Download each chosen image into the workspace (under 1 MB), open it with `voir_image`, and keep only those that match what the slide or section says. Never use `generer_image` for a serious document: its quality is poor, so keep it for light, playful content.

## Look at the result before delivering

You do not see pixels yourself, so an image can be cut off, too small or badly placed without you knowing. After generating the file, and whenever it contains images, call `gerer_execution_code` with `action: "voir_image"` and `url_fichier` set to the link returned by the generation tool (or `path` for a file built in the sandbox). `page` picks the page or slide (from 1). The answer is the real rendering plus a written analysis that tells, for the image on that page, whether it is whole or cut at an edge and how much of the page it takes. Look at every page or slide that has an image (at least the first one of each kind, and always the ones the user will notice). Fix what is wrong, then generate again and look again: an image cut at an edge needs `cadrage: "entiere"` or a different `position`; an image under about a quarter of the page width or slide area is too small, so raise `taille`, or drop the image if it cannot be read at that size. Never say the document is ready before you have looked at its images.
