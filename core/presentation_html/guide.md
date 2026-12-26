**English version** · [Version française](./guide.fr.md)

# Designing a presentation in HTML

You design the presentation yourself. Classinus imposes no layout, colors or style. This guide gives good practices, things to avoid and technical constraints.

## Before designing

1. **The story.** One sentence per slide stating its conclusion. Read in order, these sentences already make the case.
2. **The visual direction.** For this subject, audience and room: background, colors, fonts, grid. It should feel impossible to reuse as is for another subject. Drop your first idea if it would suit any subject.

## Good practices

- A slide title states the conclusion, in one or two lines.
- One idea per slide. Detail goes into the speaker notes.
- Form follows content: a comparison, a sequence, a proportion and a single figure are not shown the same way.
- The composition uses the whole slide, with clean alignment and deliberate empty space.
- Titles and figures contrast clearly in size with body text.
- Compositions change from slide to slide, the visual direction stays.
- The cover, seen alone, states the subject and sets an intention.

Example of judgment. Weak: "Results", then six bullets. Strong: "Sign-ups grew sevenfold in one year", with a chart that shows it.

## Avoid

- Colored lines under titles, decorative edge bars, rows of identical cards by reflex, a small all caps label above every title.
- Decorative emojis, hollow phrases, lists always in threes, long dashes and double hyphens.
- Cream or navy and gold backgrounds picked out of habit.
- An empty "Thank you" slide.
- Any invented name, figure, date or quote. Mark what is missing as "[to complete]".

## Technical constraints

- Reply with a single HTML document: one `<style>` block, then one `<section class="slide">` per slide. Each slide is 1280 x 720 pixels and nothing leaves it.
- No script, no external resource (no online font, image or stylesheet).
- Fonts: Calibri, Cambria, Arial or Times New Roman.
- Text at least 18 px, source notes at least 14 px.
- Text is real text in HTML elements, never inside an SVG drawing.
- No `::before`, `::after`, `filter` or `transform`: they become images or move during conversion.
- Leave slack in text blocks: PowerPoint may wrap lines a little differently from the browser.
- Speaker notes: `<template data-pptx-notes>notes text</template>` inside the section.

## Stand apart

Dark green with Cambria titles is the easy way out: use it only if the subject truly calls for it. Draw the palette from the subject itself (materials, places, objects, era), and vary light or dark background, fonts and grid from one presentation to the next.

## Motion

- Transition: `data-transition` attribute on the section, `fondu`, `pousser` or `balayer`.
- Click to appear: `data-animation="apparition"` attribute on a block. Blocks appear in HTML order.
- Only if the person asks or if it helps follow the argument.
- Keep table cell padding and leave room for a title that wraps to two lines.

## Tables and charts

- Write a table with `<table>`.
- A chart is an empty block with a width and a height, never drawn by hand:

```html
<div data-graphique='{"type":"colonnes","categories":["2025","2026"],"series":[{"nom":"Sign-ups","valeurs":[120,900]}],"couleurs":["#C2410C"],"en_avant":1}' style="width:720px;height:400px;color:#1c1c1c;font-family:Calibri"></div>
```

`type`: `colonnes`, `barres`, `ligne` or `anneau`. `couleurs`: the accent color, then the next ones when there are several series or slices. `en_avant`: the index (from 0) of the value the title talks about, the others are greyed. The chart title is the slide title.
