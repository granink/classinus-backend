# PowerPoint version styles

The first version of a presentation uses one of the 8 visual languages of `core/langages_pptx.py`. The other
versions get a layout imposed by the server (`core/styles_imposes_pptx.py`): `affiche`, then `rapport`. The model
still chooses colours and fonts.

An imposed style is a module `core/style_<name>_pptx.py` with a `Style` class. While the module is missing, its
version is not built. The same three cards rule applies to Word and PDF (`core/cartes_styles.py`).

`affiche`: white title in a color block on the left, full color page for paragraphs and sections, banded table, tallest bar in the accent color, very large cover title, numbered lists, one dominant figure (the first percentage, else the first one), timeline with numbered dots.

`rapport`: title in a left column, two columns of text with a drop cap, key figure next to the bars, serif type, thin rules, large numbers; a percentage among the figures becomes a doughnut chart.
