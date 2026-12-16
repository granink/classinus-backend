# Rich displays: instructions given to the model

[English version] · [Français](AFFICHAGES_RICHES.fr.md)

The code blocks that Classinus writes in a message (`widget`, `animation`, `chart`, `svg` and others) are described to the model in `core/profils_agents.py`, in the "display formats" section of its instructions. The frontend renders them (see `docs/AFFICHAGES_RICHES.md` in `classinus-frontend`).

## Fonts in widgets and 2D/3D animations (16 December 2026)

- The font of the conversation (a reading serif) is applied by default to widgets and animations, so they blend into the messages. The frontend injects it into the isolated frame; the model does not declare it.
- The model may choose another font when it clearly suits the request better (fixed width for code or a digital display, sans serif for a tool interface, script or strong serifs for a creative visual). It uses `font-family` in a widget and the `fontFamily` attribute of `S.texte` in an animation.
- It is limited to fonts already on the device (Georgia, Palatino, Trebuchet MS, Verdana, Impact, Courier New, ui-monospace, system-ui, cursive). Never a font file or an external font link: the frames cannot load them.
- Colors and backgrounds are still never written by the model: the theme provides them.
