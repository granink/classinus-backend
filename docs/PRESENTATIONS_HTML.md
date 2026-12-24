**English version** · [Version française](./PRESENTATIONS_HTML.fr.md)

# PowerPoint presentations designed in HTML (prototype)

The model designs each slide in HTML (1280 x 720). The server converts it to an editable PowerPoint file. This pipeline is not connected to the chat yet and does not replace the current tool.

| File | Role |
|---|---|
| `core/presentation_html/guide.fr.md`, `guide.md` | Instructions to the model: good practices, things to avoid, technical constraints. No layout imposed |
| `core/presentation_html/convertir.py` | Reads the reply, renders headless, converts with dom-to-pptx (MIT) |
| `core/presentation_html/objets_natifs.py` | PowerPoint charts with editable data |

HTML tables become PowerPoint tables. Text, shapes and speaker notes remain editable.

**Setup:** `npm install` in `core/presentation_html`, then Playwright's Chromium. The `PRESENTATION_BUNDLE` variable points to another file. The Docker image does not install these packages yet.

**Security:** the page forbids model scripts and all network access. Only embedded images are read.
