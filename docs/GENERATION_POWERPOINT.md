# PowerPoint diagrams, transitions and animations

**English version** · [Version française](GENERATION_POWERPOINT.fr.md)

The `generer_document_powerpoint` tool builds a `.pptx` file. The deck is built in `core/generation_pptx_riche.py` (no storage and no network), stored by `core/generation_documents.py`, and described to the model in `core/outils_generation_documents.py`. This page covers the three features added on 20 December 2026: diagrams, transitions and animations. All settings are in `PARAMETRES` at the top of the builder.

## Diagrams: `schema`

A slide can carry `"schema": {"type": "processus" or "cycle", "etapes": [...]}`. Each step is a short text or `{"titre": ..., "texte": ...}`.

- **Process**: steps in a row, joined by arrows. More than 4 steps go on two rows, the arrow from the end of the first row to the start of the second one bends under the first row.
- **Cycle**: steps placed on a circle, the last one points back to the first. From 3 to 8 steps. Outside that range a process is drawn and the model is told.
- Up to 8 steps per slide. A longer diagram continues on the next slide, whose title carries the mention (2/3), as for any content: nothing is lost.
- The steps are real rounded rectangles and the arrows are real connectors glued to the steps. In PowerPoint, moving a step moves its arrows, and the text stays editable.
- The font size shrinks until the text fits its step. If it still does not fit, the model is warned (a warning sentence) to shorten the text.
- An unusable diagram (not a dictionary, fewer than two steps, unknown type) is reported to the model and not drawn.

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

## What is not done

- No other per-shape animation, no exit effect, no automatic timing: a presentation that moves by itself is a different feature.
- Diagrams other than process and cycle (trees, matrices) are not built.

## Tests

`tests/test_generation_pptx_riche.py` checks the shapes and glued arrows, the two rows, the closed cycle without overlap, the continuation, the warnings, the order of the XML elements that PowerPoint requires for transitions and animations, and that a continuation keeps the transition.
