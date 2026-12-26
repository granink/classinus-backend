# PowerPoint version styles

The first version of a presentation uses one of the 8 visual languages of `core/langages_pptx.py`. The other
versions get a layout imposed by the server (`core/styles_imposes_pptx.py`): `affiche`, then `rapport`. The model
still chooses colours and fonts.

An imposed style is a module `core/style_<name>_pptx.py` with a `Style` class. While the module is missing, its
version uses another of the 8 languages.

`affiche`: very large cover title, numbered lists, dominant first figure, timeline with numbered dots.
