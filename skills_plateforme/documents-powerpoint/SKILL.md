---
name: "PowerPoint Presentations"
description: "Official Classinus method for creating or editing a readable PowerPoint presentation (.pptx): 16:9 format, one idea per slide, native charts, and speaker notes. Read before producing a .pptx file."
---

# PowerPoint presentations (.pptx)

Use this skill when the user wants a PowerPoint file created or modified. If they only need a presentation outline to read in the reply, do not create a file.

[English version] · [Français](SKILL.fr.md)

## 1. The rule: you design the presentation

Classinus imposes no layout, no structure, no font, no color and no decoration. You decide them from the subject, the room and the purpose of the presentation, with your own designer's judgment. There is no house template to reproduce: two presentations, like two AI models, must be able to give clearly different results. Classinus only gives you good practices and what to avoid.

Build the file yourself in the sandbox (`gerer_execution_code`), with `python-pptx` or the Node library `pptxgenjs`, going down to PowerPoint XML when needed. Before writing code, decide in a few lines who will watch, what the room must remember, and which visual direction you take. Do not keep the library's default look, and do not reach by reflex for the layout you would make for any subject.

`generer_document_powerpoint` stays available in three cases: the sandbox does not work, the person asks for this quick template, or a presentation started with that tool must be continued. For more than about 40 slides or an exact slide count, use `generer_document_long` with `format: "powerpoint"`.

## 2. Good practices

**The cover decides everything.** Seen alone, it states the subject and announces an intention.

**On every slide.**
- One idea. The title states the conclusion, not the section name.
- Little text: the slide supports the speaker, it does not replace them. Detail goes into the notes.
- Form follows content: a comparison, a sequence, a proportion, a hierarchy or a figure are not shown the same way. A bullet list is the last resort.
- The composition uses the whole slide, with clean alignment and intentional empty space.

**From start to end.**
- One direction held throughout (sizes, fonts available in PowerPoint, colors, margins), with compositions that change with what each slide says.
- 16:9, text readable from the back of the room, strong contrast.
- Native charts, native tables and real shapes, so the person can edit them.

**Examples of judgment.** They are about quality, never a layout to copy.
- Weak: "Results" followed by six bullets. Strong: the title gives the result and a visual proves it.
- Weak: the same deck for a biology class, a pitch and a financial review. Strong: you can guess the field before reading.
- Weak: the same composition repeated ten times. Strong: the rhythm follows the story.

**Break your reflexes.** Without effort, a model produces the same presentation every time. Before coding, write down the choices that came to you first: cover background, page background, title font family, colors, title position, way of showing figures. These are your reflexes: change them, except those the subject or the request specifically justifies. Then pick a direction drawn from this subject, this place and this audience (their objects, materials, documents), one that would not fit another subject as it is.

## 3. Never do this

**Signs of AI.** Em dashes and double hyphens, decorative emojis, hollow phrases, lists always in threes, bold scattered everywhere, titles all built the same way, a colored line under every title, rows of identical cards by reflex, icons with no reason, an empty "Thank you" slide.

**Anything false.** No invented name, figure, date, quote or reference. What is missing is asked for, or clearly marked "[to be completed]".

**Layout faults.** The library's default theme, text that overflows or leaves the slide, shapes overlapping by accident, body text under 14 pt, hand typed bullets, visible Markdown marks, a rainbow of colors, stretched images.

## 4. Motion, notes and formulas

- Motion only if the person asks for it or presents live. For a diagram explained aloud, each step can appear on click with its arrow (the slide's `p:timing` XML element, which you write yourself). Check that the file still opens afterwards.
- Speaker notes: `slide.notes_slide.notes_text_frame.text`.
- Formulas never stay as LaTeX code: draw them as images (for example with matplotlib) or write real PowerPoint equations.
- A template provided by the person (.pptx or .potx): import it into the sandbox and keep its theme and layouts.

## 5. Look before delivering

Save the .pptx in the workspace, then call `gerer_execution_code` with `action: "voir_image"`, `path` to that file and `page` to pick the slide: the cover, then the busiest slides and every slide with a picture (whole, not cut at an edge, large enough to read). Judge harshly: would you project it as it is? Also check by code that every shape stays inside the slide. Fix and look again. If rendering stays impossible, say that the layout was not checked.

Technically: set `slide_width = Inches(13.333)` and `slide_height = Inches(7.5)`, a command lasts 3 minutes at most, run_command accepts 10000 characters, long content goes into several files. If the library is missing, install it with pip, after `demander_acces_reseau` for pypi.org if the network is closed.

## 6. Deliver

`download_files` with `path` to the single .pptx file: it gets its link. End with one sentence on the thread of the presentation and what the person should check.

## 7. Modify an existing presentation

Choose the simplest method that fits:

- For a simple change (replace a text, add or delete a slide, change the speaker notes), call `modifier_document_conversation` with the real `url_fichier` link. No sandbox is needed and the original stays unchanged. Read the file first with `lire_document_conversation` to know its exact content.
- For anything that needs fine control (layouts, images, charts, positioning of shapes), follow the steps below in the sandbox.

1. Copy the attached file into the sandbox with `importer_fichier` (use the real `url_fichier` link shown after the attachment; never invent one).
2. Open it with `Presentation(path)`, preserve its layouts and theme, and change only what was requested.
3. Save under a new name. Leave the original unchanged.

## Images

Only when images would really help (not for a contract, a letter, a plain report, figures). Before writing, ask the user in one short sentence of your own whether they want pictures; do not add any without a yes. If yes, find them with `rechercher_image` and keep only results that really fit. If nothing relevant comes out, use a free image site (the Interface design skill gives examples: that list is only an example, any other free and legal site that fits is possible). Check first that the site is reachable (`network` action): the example sites normally already are, so use them directly. Only for a site that is not reachable, say in the chat which one you would like to use, then call `demander_acces_reseau`. Download each chosen image into the workspace (under 1 MB), open it with `voir_image`, and keep only those that match what the slide or section says. Never use `generer_image` for a serious document: its quality is poor, so keep it for light, playful content.

