---
name: "Widgets"
description: "Official Classinus method for writing a widget block in the chat: a small standalone interactive tool (fields, buttons, sliders, canvas) in HTML, CSS and JavaScript. Read before writing any widget or html block."
---

[English version] · [Français](SKILL.fr.md)

# Widgets

Use this skill before writing a widget block (the block opened with three backticks and the word widget or html). It is a small standalone interactive tool shown in the conversation. The choice between widget and animation is made in the chat instructions, not here.

## 1. One block, everything inside

- Put the HTML structure, the style in a style tag and the script in a script tag in this one block. Never split them in several blocks: CSS and JavaScript alone display nothing without HTML to style or animate.
- A fixed SVG drawing, with no JavaScript and no interaction, goes in the svg block instead.
- If the user only asks for the code and does not want to see it run, give it in a normal code block.
- If the user asks for CSS alone with no HTML, do not write it as if it would display: explain that it cannot show anything alone.

## 2. Theme and colors

The theme (light or dark), the colors and the font are provided by the app and follow the theme of the user. Write NO color and NO background, neither in CSS nor in JavaScript.

- Fields, buttons, sliders, titles, paragraphs, tables and links are already styled: do not style them.
- To color an element use var(--dj-texte), var(--dj-muet), var(--dj-surface), var(--dj-bordure), var(--dj-accent), and var(--dj-a) to var(--dj-d) to tell elements apart.
- The class dj-carte gives a framed area.
- In a canvas or in JavaScript, read THEME (THEME.texte, THEME.accent, THEME.a...) at every drawing and redraw on the dj-theme event of window.
- If the user asks for a precise color or theme, follow the request.

## 3. Fonts

The font of the conversation (a reading serif) is applied by default so the widget blends in: do not declare it again. If another font clearly improves what is asked (fixed width for code or a numeric display, sans serif for a tool interface, cursive or strong serifs for a creative visual or a poster), choose it with font-family on the element concerned. Stay with the fonts already on the device (Georgia, Palatino, 'Trebuchet MS', Verdana, Impact, 'Courier New', ui-monospace, system-ui, cursive), never a font file or an external link. When in doubt, leave the font alone.

## 4. Stay readable

Write one sentence before the block to announce what the person is about to use.
