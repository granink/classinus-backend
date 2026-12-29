# PowerPoint diagrams, transitions and animations

**English version** · [Version française](GENERATION_POWERPOINT.fr.md)

The `generer_document_powerpoint` tool builds a `.pptx` file. The deck is built in `core/generation_pptx_riche.py` (no storage and no network), stored by `core/generation_documents.py`, and described to the model in `core/outils_generation_documents.py`. This page covers the three features added on 20 December 2026: diagrams, transitions and animations. All settings are in `PARAMETRES` at the top of the builder.

## Diagrams: `schema`

A slide can carry `"schema": {"type": "processus" or "cycle", "etapes": [...]}`. Each step is a short text or `{"titre": ..., "texte": ...}`.

- **Process**: steps in a row, joined by arrows. More than 4 steps go on two rows, the arrow from the end of the first row to the start of the second one bends under the first row.
- **Cycle**: steps placed on a circle, the last one points back to the first. From 3 to 8 steps. Outside that range a process is drawn and the model is told.
- Up to 8 steps per slide. A longer diagram continues on the next slide, whose title carries the mention (2/3), as for any content: nothing is lost.
- Steps are real shapes and their text stays editable. In a process, the arrows are connectors glued to the steps. In a cycle, they are arcs that follow the circle (editable, but they do not follow a moved step).
- The font size shrinks until the text fits its step. If it still does not fit, the model is warned (a warning sentence) to shorten the text.
- An unusable diagram (not a dictionary, fewer than two steps, unknown type) is reported to the model and not drawn.

## Drawn illustrations: `dessin` (27 December 2026)

A slide can carry `"dessin": {"elements": [...]}`: a scene made of editable PowerPoint shapes (sun, cloud, drop, mountain and so on), labels and curved arrows, placed as percentages of the area under the title. The code is in `core/dessin_libre_pptx.py`. An unknown shape is reported to the model.

## Content received as a list

If `contenu` or `puces` arrives as a list of `{"titre", "texte"}` objects, even written as a string, it becomes bullets with a bold title. The raw structure is never shown.

## Transitions: `transition`

- Deck level: the `transition` argument of the tool gives every slide the same entrance effect. Values: `fondu` (fade), `poussee` (push), `balayage` (wipe). Accents and case are ignored.
- Slide level: the key `"transition"` of a slide replaces it, and `"aucune"` removes it for that slide.
- A continuation of a deck (`url_presentation`) keeps the transition chosen at the start; it is stored with the other look settings in the file.
- An unknown name is reported to the model and ignored.

## Animations: `animation`

- A slide with bullets can carry `"animation": "puces"`: the bullets appear in a fade, one per click, each bullet with its sub-bullets.
- It needs at least two bullets. Otherwise nothing is added and the model is told.
- A slide with a diagram can carry `"animation": "etapes"`: the steps appear one per click, each with the arrow that leads to it. In a cycle, the arrow that closes the loop arrives with the last step. A diagram cut over several slides (2/3, 3/3) is animated the same way on every part.
- It needs a diagram of at least two steps. Otherwise nothing is added and the model is told.
- Only bullets and diagram steps are animated, never titles, images, tables or charts.

## Visual languages: `langage` (21 December 2026)

Colors and fonts were already chosen by the model, but the structure of the slides was the same everywhere. A visual language now changes the structure itself. The catalogue lives in `core/langages_pptx.py` (data and cover placement) and is drawn by `core/generation_pptx_riche.py` and `core/theme_pptx.py`.

| Language | What changes |
|---|---|
| `classique` | title on the left with a rule under it, side-stripe cards, round bullets (the original look) |
| `editorial` | centered cover between two rules, titles with a small square and no rule, outlined cards, dashes |
| `moderne` | a wide color band behind every title, two-panel cover, rounded cards, a thin rule at the foot |
| `entreprise` | a vertical bar before the title, a colored strip on the left edge, wide-band cover, square bullets |
| `magazine` | title on a tab stuck to the edge, cover with the title low under a band, tinted background, arrow bullets |
| `epure` | very airy: framed cover, titles without ornament, outlined cards, thin dashes |
| `vivant` | centered titles with a short rule, colored corner, tinted background, rounded cards, centered cover |
| `solennel` | a thin frame around every page, centered titles, framed cover, diamond bullets |

- **What a language sets:** where the cover title sits and its decor, the header of every content slide (rule, band, vertical bar, tab, centered), a decor behind the text (side strip, foot strip, frame, corner), a tinted page background, the shape of key figure cards, the shape of diagram steps and the bullet symbols.
- **Choice:** the model always passes `langage` for a new deck, otherwise the tool refuses. Nothing is drawn from the title. An unknown name counts as no choice.
- **Continuation and versions:** a continuation (`url_presentation`) keeps the language of the beginning. A deck made before this feature stays `classique`. Card 1 is one of the 8 languages, cards 2 and 3 are `affiche` and `rapport`.
- **Template and old decks:** with a user template or a deck made before the theme existed, the language is ignored (`classique`): the template wins.
- **Cover and background live in the layouts**, so changing the theme in PowerPoint still restyles every slide. Animations and transitions work with every language.
- **Free mode:** only when the person, after a first delivery, asks for more variety than the languages give, the model builds the file itself in the sandbox. Never as the first step.

## Filling the page (26 December 2026)

Columns are drawn by `core/colonnes_pptx.py`.

- **Single-sentence columns:** one card per column, shaped by the visual language, in the middle of the page, without a bullet. A text too long for a card keeps the ordinary layout.
- **Other columns:** the block is vertically centred when it fits on one page.
- **Process:** taller boxes, larger text at the same size in every step; a number stays on the same line as the word that follows it.

## Variety between pages (26 December 2026)

`core/variete_pptx.py` draws a short list in three ways that alternate from one page to the next: the usual list, cards side by side, or bands one under another. The text is not changed, and colours, fonts and card shapes stay those of the visual language.

A single sentence on a page is shown without a bullet, larger, in the middle of the page.

- **Pages concerned:** 3 to 6 bullets of at most 120 characters, on a single page, with no number, sub-bullet, formula, code, image, table or chart.
- **Never:** with the `classique` language, with a template supplied by the person, or when an animation is requested.

## Charts (25 December 2026)

Charts stay real PowerPoint charts, styled by `core/graphiques_pptx.py`.

- **Columns and bars:** values are written on them, with no scale and no gridlines. Above 12 values, a pale scale replaces the values.
- **Lines:** pale scale and the last value of each line. Two close ends are written one above, the other below.
- **Single series:** its name (often the unit) is written above the chart, with no title inside the chart.
- **Order and numbers:** horizontal bars follow the given order; thousands are separated and decimals kept (two at most).

## What is not done

- No other per-shape animation, no exit effect, no automatic timing: a presentation that moves by itself is a different feature.
- Diagrams other than process and cycle (trees, matrices) are not built.

## Tests

`tests/test_generation_pptx_riche.py` also checks that every visual language builds without warning or overflow, that the structures differ, that a continuation keeps its language and that animations work with each one. It checks the shapes and glued arrows, the two rows, the closed cycle without overlap, the continuation, the warnings, the order of the XML elements that PowerPoint requires for transitions and animations, and that a continuation keeps the transition.

## SVG drawings

A slide can carry an `svg` key: a complete SVG document written by the chosen model. `core/dessin_svg_pptx.py` removes scripts and external resources, renders a PNG copy with Chromium (no network) and places the vector image with that fallback. Recent PowerPoint shows the SVG and can convert it to shapes; other readers show the PNG. Text that overflows or overlaps inside the drawing is reported to the model so it can redraw it. The `dessin` key (editable shapes) is still available.

## Two images on one slide

With two images (or an image and a drawing), `core/deux_images_pptx.py` places them side by side on the same slide, without overlap. The positions `haut` (top) and `bas` (bottom) with no text stack them. A short text stays above; a long text keeps its own pages, before the images page. The model is still free to give each one its own slide. Three images or more keep being spread over several pages.

## Drawn cover and motif (28 December 2026)

The chosen model can draw the cover with the `couverture_dessin` argument: a full-bleed SVG, a small `motif` SVG, and the position of the `titre`, the `sous_titre` and an optional giant `mot`. Those three texts stay editable PowerPoint text. `core/couverture_dessinee.py` places everything.

- **Colors by role:** the SVGs write `{principale}`, `{accent}`, `{fond}`, `{texte}`, `{couverture}` and `{texte_couverture}`, so the other versions recolor the drawing.
- **Consistency across slides:** the motif comes back at the top right of content slides (the title width shrinks accordingly) and large on section slides.
- **Continuing a presentation:** the motif already placed is reused.
- **Limits:** not on the person's own `.pptx` template. Fonts stay those of the list. Drawing quality depends on the model. An unreadable drawing is reported to the model and the usual cover is kept.
- The PNG fallback is rendered by `core/dessin_svg_pptx.py` (Chromium, no network).
- **Guaranteed from the first call (29 December 2026):** a missing or unreadable drawing is requested from the model the person selected (`core/couverture_secours.py`); as a last resort the usual cover is kept. The call is never refused for this, nor for a missing `langage` or `autres_versions`, which the server fills in.
