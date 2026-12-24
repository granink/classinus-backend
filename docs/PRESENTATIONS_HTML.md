**English version** · [Version française](./PRESENTATIONS_HTML.fr.md)

# PowerPoint presentations designed in HTML 

The model designs each slide in HTML (1280 x 720). The server converts it to an editable PowerPoint file. It powers the chat tool `generer_document_powerpoint` (`service.py`, `modele_classinus.py`). Long documents (`generer_document_long`) keep the old generator.

| File | Role |
|---|---|
| `core/presentation_html/guide.fr.md`, `guide.md` | Instructions to the model: good practices, things to avoid, technical constraints. No layout imposed |
| `core/presentation_html/convertir.py` | Reads the reply, renders headless, converts with dom-to-pptx (MIT) |
| `core/presentation_html/objets_natifs.py` | PowerPoint charts with editable data |

HTML tables become PowerPoint tables. Text, shapes and speaker notes remain editable.

**Setup:** `npm install` in `core/presentation_html`, then Playwright's Chromium. The `PRESENTATION_BUNDLE` variable points to another file. The Docker image installs them.

**Security:** the page forbids model scripts and all network access. Only embedded images are read.

## Full chain (batches 4 to 6)

| File | Role |
|---|---|
| `chaine.py` | `creer` and `modifier`: plan, slides in parallel, retries, at most two corrections |
| `controle.py`, `apercu.py` | Automatic checks, then images of the real file (LibreOffice) for the review |
| `modele_fourni.py` | The person's PowerPoint template (16:9 reused fully, otherwise colors and fonts only) |
| `mouvements.py` | Transitions and click animations |

The model is supplied by the caller: `appeler(consignes, message, images)`. Limit: a modification starts from the original HTML, manual edits made in PowerPoint are not carried over.
