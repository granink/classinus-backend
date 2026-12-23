# Rich displays: instructions given to the model

[English version] · [Français](AFFICHAGES_RICHES.fr.md)

The code blocks that Classinus writes in a message (`widget`, `animation`, `chart`, `svg` and others) are described to the model in `core/profils_agents.py`, in the "display formats" section of its instructions. The frontend renders them (see `docs/AFFICHAGES_RICHES.md` in `classinus-frontend`).

## Fonts in widgets and 2D/3D animations (16 December 2026)

- The font of the conversation (a reading serif) is applied by default to widgets and animations, so they blend into the messages. The frontend injects it into the isolated frame; the model does not declare it.
- The model may choose another font when it clearly suits the request better (fixed width for code or a digital display, sans serif for a tool interface, script or strong serifs for a creative visual). It uses `font-family` in a widget and the `fontFamily` attribute of `S.texte` in an animation.
- It is limited to fonts already on the device (Georgia, Palatino, Trebuchet MS, Verdana, Impact, Courier New, ui-monospace, system-ui, cursive). Never a font file or an external font link: the frames cannot load them.
- Colors and backgrounds are still never written by the model: the theme provides them.

## What a file, an image or a sound looks like in the chat (21 December 2026)

The permanent instructions do not describe how files, images and sounds appear in the chat. Classinus learns it at the moment it needs it: when a tool has just returned a file, `core/consignes_affichage.py` adds a short text to that tool's result (hooked in `core/execution_outils.py`, next to the file detection).

- Three families, recognised by the file extension: documents (card, reader on the right, stacked cards, automatic opening of the first file), images (thumbnail, mosaic when written one after another without a blank line, row when mixed with a platform video) and sounds or videos (built-in player).
- Each family is told once per exchange: the text starts with a marker, and it is not added again while an earlier message already holds it.
- Nothing is added to the system prompt. If the frontend changes how these appear (`composantsMarkdownRiches.tsx`, `FichierChip.tsx`, `useOuvertureAutoReponse.ts`), the texts in `core/consignes_affichage.py` must follow.
- Test: `tests/test_consignes_affichage.py`.
- Link of a published site: the same module holds `TEXTE_SITE_PUBLIE`, added to the result of `publier_page` (`core/publication_page_workspace.py`, function `publier`). It says the link is written as `[site name](address)`, shows with a small globe, opens in the reader beside the conversation when there is one (otherwise in a new tab), and never opens by itself. It follows `components/chat/LienSitePublie.tsx`.

## What Classinus knows about the rest of its environment (21 December 2026)

Classinus must know what the application shows on its own, so it does not redo it in text. Each case is told at the one place that fits, never by growing the permanent instructions:

- **Already told by the tool result:** a browser screenshot (`core/captures_modele.py`, "shown to the person"), an MCP widget (`NOTE_POUR_LE_MODELE` in `core/ressources_ui.py`), tool calls (`<appels_outils>`), sources (`<citations_sources>`), searched images and videos (`images_trouvees`, `videos_trouvees`).
- **Confirmation card of a sensitive action:** `TEXTE_CONFIRMATION` in `core/consignes_affichage.py`, added to the result of an action the person has just approved (`core/main.py`, resume after confirmation), once per exchange. It says the application shows the card itself, so there is no need to ask again in the text. A refusal now says it came from the confirmation card.
- **Reflection, tables and code:** these have no moment to attach a note to (they can appear in any answer), so a single short section `<environnement_chat>` (about 230 characters) sits in the display instructions of `core/profils_agents.py`. It says the reflection is shown folded in the tools line (do not copy it into the answer), a table sorts with a click on a column, a code block can be copied, and a Python block runs with a button. It follows `LigneReflexion.tsx`, `TableauMessage.tsx` and `BlocCode.tsx` in the frontend.
- **Size ceiling:** `tests/test_environnement_chat.py` fails if the display instructions grow beyond their ceiling, so a new rule has to go where it is needed first.
