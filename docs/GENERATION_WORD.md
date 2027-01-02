# Word document generation

**English version** · [Version française](GENERATION_WORD.fr.md)

The `generer_document_word` tool builds a `.docx` file from a title and markdown text. The code lives in `core/generation_word_riche.py` (file construction), `core/generation_documents.py` (storage, PDF preview, reloading a previous document) and `core/outils_generation_documents.py` (MCP tool and the description given to the model).

## What the markdown can contain

| Element | Syntax |
|---|---|
| Headings | `#` to `####` |
| Text | `**bold**`, `*italic*`, `<u>underlined</u>`, `~~strikethrough~~`, `` `code` ``, `[link](https://...)` |
| Lists | bullets (`- `) and numbered (`1. `), sub-levels by indentation |
| Tables, quotes, code, separators | `\| a \| b \|`, `> `, ```` ``` ```` blocks, `---` |
| Formulas | `$x^2$` inside a sentence, `$$...$$` or `\[...\]` on their own lines, `\(...\)` |
| Images | `![caption](https://public-link)` alone on its line |
| Page break | a line `\newpage` (or `\pagebreak`, `<pagebreak>`, `[page break]`) |
| Alignment | `:::center` (or `:::right`, `:::justify`), paragraphs, then `:::` |

LaTeX formulas are converted into real Word equations (editable in Word) with the `latex2mathml` and `mathml2omml` libraries. If a formula cannot be converted, its LaTeX text stays as is in the document. An amount such as `5$ then 10$` is never mistaken for a formula.

## Tool options

- `couleurs`: `{"principale", "accent", "texte"}`. No theme is imposed: the AI chooses colours to suit the content. Text that would be unreadable on the white page is adjusted automatically. With no colour, a hue is derived from the title.
- `police`, `police_titres`: one of the fonts in `PARAMETRES["polices"]`.
- `page_de_garde` (cover page, with `sous_titre`, `auteur`, `date`), `sommaire` (table of contents), `langue` (`fr` or `en`: language of the labels added to the document).
- `en_tete`: text written at the top of every page (except the cover page, which keeps its page number), given on the first call.
- `\tag{1.4}` at the end of a displayed formula: the number is written on the right, the formula stays centred. `formats` (`["docx", "pdf"]`) also delivers a PDF made from the same Word file. `exigences` lists what the person asked for and that the server checks on the finished file. These three settings are described in [Equation numbers, header, PDF with the Word file and compliance](./GENERATION_CONFORMITE.md).
- The table of contents is a clickable list of headings (levels 1 to 3) with a dotted leader and the real page number. The server converts the finished file with LibreOffice (`core/pagination_word.py`), finds the page of each heading and writes it in the page-number field (`PAGEREF`). A title it cannot find (for example one containing a formula) keeps an empty number, never an invented one. Word recalculates the numbers by itself (F9 or printing), and they can differ slightly from LibreOffice's pagination. For a document written in several calls, the numbers are filled in at the last call.

## Long documents

A single tool call is limited by the model's reply length, so a long document is written over several calls:

1. First call: title, options and first sections, with `suite_a_venir=true`. No PDF preview is converted and nothing is stored in the library.
2. Following calls: `suite_du_document` receives the link returned by the previous call, and `contenu_markdown` holds only the new sections. The theme, language, cover page and table of contents from the start are kept, and the table of contents is rebuilt with all headings.
3. Last call: `suite_a_venir=false`. It delivers the final document and its PDF preview, and saves it in the person's library.

Heading colours are written twice: on each heading style (`Title`, `Subtitle`, `Heading 1` to `Heading 9`) and on its linked character style (`Heading1Char`, `TitleChar`...). Word ignores the linked style, but other readers apply it on top of the heading, among them `docx-preview`, the engine of the Classinus reader: left alone, it kept the blue of the base Word template and every heading looked blue. `_aligner_styles_lies` (`core/generation_word_riche.py`) copies each heading style into its linked style, and `TestStylesDeTitresSansBleuDuModele` fails if a heading ever turns back to the template blue.\n\nTheme, colour and language are stored in the file properties (comments) so the continuation keeps the same style. Intermediate files stay in storage (`documents/<identifier>.docx`) without being added to the library.

## Texts written by the server in the document

The words the server adds on its own (the heading of the table of contents, the placeholder for an unavailable image) are not in the code. They are read from the Supabase table `textes_documents` (columns `cle`, `langue`, `texte`, primary key `cle` + `langue`), one row per text and per language. Today: `sommaire` (`Sommaire` / `Table of contents`) and `image_indisponible` (with `{alt}` replaced by the image caption). To change a word or add a language, edit the table: no deployment is needed.

- Reading goes through `core/textes_documents.py`: one query for the whole table, kept in the server memory and refreshed in the background (`TEXTES_DOCUMENTS_CACHE_SECONDS`, 300 by default). A document never waits for a refresh.
- Every new key carries its English version and its French version, in the same change.
- If the database is unreachable, the fallback values in `PARAMETRES["libelles"]` are used and the error goes to the logs, so a document is never blocked by a text.
- Migration: `migrations/2026_12_12_textes_documents.sql`.

## Security

- Images are downloaded by the server: every address goes through `core/securite_url.py` (internal addresses refused) and then `core/requests_externe_sur.py` (the address actually reached is checked, redirects included). Limits are in `PARAMETRES`: 8 MB and 40 million pixels per image, 10 seconds per image, 20 images and 60 seconds in total per call.
- `suite_du_document` only accepts the link of a `documents/<identifier>.docx` file in our own storage. Any other address is refused before any download.
- A problematic image or setting never makes the document fail: a placeholder text is inserted and a warning is returned to the model.

## Tests

`python -m unittest test_generation_word_riche -v`

## Tables, language

The first row of every table repeats at the top of each page, and a row never splits across two pages. The file declares its language (`fr-FR` or `en-US` from the `langue` option) so Word's spell checker uses the right dictionary.

## Document appearance

- Tables: thin lines tinted with the accent colour, no vertical borders, roomier cells, every other row lightly shaded.
- Spaced headings, a rule under level 1 headings, a left bar on quotes and code blocks, light grey background for code.
- Bullets use the `•` character in the text font: the Symbol font of the base Word template is missing on many devices.
- All these settings live in `PARAMETRES`. Colours are still chosen by the AI.

## Formulas and viewers

The Classinus viewer (`docx-preview`) displays neither `<m:limUpp>` nor `<m:acc>`. After conversion, accents on a single letter become combining marks, bars become `<m:bar>`, free annotations (`\overset`) become two stacked lines, limits become a Word function, and subscripts with several elements are grouped. One viewer limitation remains: an arrow over several letters (`\overrightarrow{AB}`) is shown below them there, while Word puts it above.

## Long documents, layout and nothing left as raw code (17/12/2026)

Columns (Word and PDF): when the person asks for the text in two or three columns, the AI passes `exigences: ["colonnes:2"]` (or `colonnes:3`) on the first call. The requirement is kept in the document options and the server itself sets the body in columns at assembly, in both formats. Column blocks written by the writing model are then unfolded, so the whole document follows the same layout.

### `generer_document_long` (core/document_long.py)
For documents of 20 to 300 pages (Word, PDF or Markdown), and for long presentations of 30 to 300 slides (`format: "powerpoint"`: a chapter is a section, `pages` is its number of slides, a section title slide is added automatically, the slides are written as `## Title` plus short bullets, and the real slide count of the .pptx file is read back). The chat AI only supplies the plan (chapters with target pages and a short instruction). The server then:
1. writes each chapter with a writing model, one chapter per reply when the model's output limit allows it, until the chapter reaches its target length (a premature end marker does not close a chapter that is under 75% of its target);
2. assembles the file (a page break between chapters) and **counts the real pages** (LibreOffice conversion for Word, the renderer for PDF);
3. if the file has fewer than 92% of the pages wanted, reopens every chapter with extra words and starts again (at most 2 times), then delivers and states the real page count.

Writing happens in the background (`core/document_long_fil.py`): the tool returns at once, a server thread writes, delivers and files the document in the library, even with the page closed. A call with `reprise_id` returns the progress or the link; it also resumes a stopped or failed document, and `arreter=true` stops it after the current step. The chat card uses `GET /api/documents-longs/{id}`, `POST .../arreter` and `POST .../reprendre`. After a restart, running documents resume from the last save. Settings: `DOCUMENT_LONG_SIMULTANES` (2), `DOCUMENT_LONG_ATTENTE_MAX_S` (3600), `DOCUMENT_LONG_BATTEMENT_S` (30), `DOCUMENT_LONG_PERIME_S` (150), `DOCUMENT_LONG_ESSAIS_MAX` (4), `DOCUMENT_LONG_DELAI_ESSAI_S` (10), `DOCUMENT_LONG_SILENCE_MAX_S` (900, longest silence allowed from a model). State (plan, text written) is saved in storage under `documents-longs/<id>.json`, only readable with the right `user_id`; the AI calls the tool again with `reprise_id`. The writing model is the one the person chose in the model picker, with the chosen effort (`core/modele_du_tour.py` notes it in memory per conversation when a message arrives; the tool copies it into the saved state, so every call of the same document uses it). When no model was chosen, the `CLASSINUS_MODELE_DOCUMENT_LONG` environment variable is the fallback (a model identifier from the catalogue), then the main Groq model. Limits: 40 chapters, 25 pages per chapter, 300 pages. After each call, the chat timeline shows the progress (for example "Long document: chapter 4 of 12").

Delivery (`core/document_long_livraison.py`): when the file is ready it is filed in the library, added as a new message in the conversation (after any reply still being written) and announced by an in-app and device notification. A failure of one action never blocks the others; each is noted in `etat["livraison"]`. A deleted conversation is not recreated. A final writing failure also sends a notification. `GET /api/documents-longs` lists the delivered documents (Documents tab of My creations). Settings: `DOCUMENT_LONG_ATTENTE_TOUR_S` (900), `DOCUMENT_LONG_PAUSE_TOUR_S` (5).

Proposals (`core/document_long_propositions.py`): from 40 target pages, the server first writes 3 proposals in parallel (short outline and opening), each with an imposed angle, shows on the card how many are ready (they do not wait for a writing slot), then waits for the choice (in the chat, on the proposed files or by replying). The detailed thumbnail and style sheet are written after the choice. The person gets a notification; with no answer, nothing is written. With fewer than 2 successful proposals, the original outline is written. Routes: `POST /api/documents-longs/{id}/choisir` (`numero`) and `POST .../autres-propositions`. Progress: `GET /api/documents-longs/{id}` returns the title and progress of each chapter, `GET .../chapitres/{numero}` the text of a finished chapter. `GET /api/documents-longs` also lists the documents not delivered yet (`en_cours`), marked under `documents-longs-comptes/<account>/`. The tool accepts `choix_proposition`, `autres_propositions` and `ecrire_directement`. Settings: `DOCUMENT_LONG_PROPOSITIONS` (1), `DOCUMENT_LONG_PROPOSITIONS_PAGES_MIN` (40), `DOCUMENT_LONG_PROPOSITIONS_NOMBRE` (3, 2 to 5), `DOCUMENT_LONG_PROPOSITIONS_EXTRAIT_MOTS` (250), `DOCUMENT_LONG_PROPOSITIONS_ESSAIS` (2), `DOCUMENT_LONG_PROPOSITIONS_RELANCES_MAX` (2), `DOCUMENT_LONG_PROPOSITIONS_ANGLES` (list among pedagogique, analytique, synthetique, pratique, narratif), `DOCUMENT_LONG_MODELE_PROPOSITIONS` (otherwise the person's model).

Final proofreading (`core/document_long_relecture.py`): after the file is built, contradictions and repetitions between chapters are detected and only the flagged chapters are fixed.

### Structured memory of a long document

Besides `pages` and `consigne`, each chapter of the plan can carry a `miniature` (role, summary, key points, what it covers, what belongs to another chapter, terms it defines, wanted blocks). The tool also takes `feuille_de_style` (one style sheet for the whole document) and `reference_style` (a short sample). The code is in `core/document_long_miniature.py`. Invalid values are refused with a message for the model; missing ones never fail. What the model did not provide is written by a server planning pass before the first chapter. A failure of that pass never blocks the document. Chapter writing receives these fields (see "What the writing model receives"). Saved states are included in the data export and deleted with the account (`core/document_long_comptes.py`).

| Environment variable | Default | Meaning |
|---|---|---|
| `DOCUMENT_LONG_MINIATURE_CHAMP_MAX` | `600` | characters per text field of a chapter outline |
| `DOCUMENT_LONG_MINIATURE_POINTS_MAX` | `12` | items per list |
| `DOCUMENT_LONG_MINIATURE_TOTAL_MAX` | `60000` | characters for all chapter outlines together |
| `DOCUMENT_LONG_STYLE_CHAMP_MAX` | `600` | characters per style sheet field |
| `DOCUMENT_LONG_STYLE_GLOSSAIRE_MAX` | `60` | glossary entries |
| `DOCUMENT_LONG_REFERENCE_MAX` | `4000` | characters of the style reference |
| `DOCUMENT_LONG_PLANIFICATION` | `1` | `0` turns the server planning pass off |
| `DOCUMENT_LONG_PLANIFICATION_CHAPITRES_PAR_APPEL` | `6` | chapters planned per call |
| `DOCUMENT_LONG_PLANIFICATION_ESSAIS` | `2` | failed attempts before a batch is skipped |
| `DOCUMENT_LONG_MODELE_PLANIFICATION` | - | model of the planning pass; empty: the writing model of the document |

### Live memory of a long document

After each finished chapter, a short call to a low cost model writes the chapter's actual summary, possible cross references and new facts (names, figures, terms, definitions, choices), then reports deviations on the outlines of later chapters. The fact sheet never loses or replaces a fact: a different value is recorded in `contradictions`. A failed summary is retried once, then the document carries on. Code: `core/document_long_memoire.py`.

The model can be changed without redeploying: column `valeur_texte` of row `document_long_modele_resume` in table `parametres_outils`, read on every call. If empty or unreadable: `DOCUMENT_LONG_MODELE_RESUME`, then the main DeepSeek model. Claude, GPT, Gemini and Grok ignore the output cap: the server then stops reading at the maximum size.

| Environment variable | Default | Role |
|---|---|---|
| `DOCUMENT_LONG_MEMOIRE` | `1` | `0` turns live memory off |
| `DOCUMENT_LONG_MODELE_RESUME` | - | fallback summary model |
| `DOCUMENT_LONG_RESUME_ESSAIS` | `2` | attempts per chapter |
| `DOCUMENT_LONG_RESUME_DELAI_SECONDES` | `120` | time limit of one call |
| `DOCUMENT_LONG_RESUME_SORTIE_TOKENS` | `4000` | requested output cap |
| `DOCUMENT_LONG_RESUME_REPONSE_MAX` | `16000` | characters read at most |
| `DOCUMENT_LONG_RESUME_CARACTERES_MAX` | `900` | characters of a summary |
| `DOCUMENT_LONG_FAIT_CARACTERES_MAX` | `200` | characters of a fact |
| `DOCUMENT_LONG_FAITS_PAR_CHAPITRE_MAX` | `40` | facts kept per chapter, figures and terms first |
| `DOCUMENT_LONG_RESUMES_DETAILLES` | `3` | latest summaries kept whole when read |
| `DOCUMENT_LONG_RESUME_COURT_CARACTERES` | `160` | length of an older summary |
| `DOCUMENT_LONG_RESUMES_TOTAL_MAX` | `6000` | target size for all summaries |

### Final proofreading

Once the file is delivered and long enough, one call reads the chapter summaries and the fact sheet and lists contradictions and clear repetitions. Only the reported chapters are corrected, one call each: the model receives the chapter cut into numbered blocks and returns only the blocks to change, the rest stays byte for byte. A correction that shortens the chapter too much or drops a figure or term of the fact sheet is refused and retried once. If a chapter changed, the file is built again. Any failure leaves the document delivered as it was, and uncorrected problems are reported to the chat AI. Proofreading needs live memory and at least two summarised chapters. Code: `core/document_long_relecture.py`.

Model: the writing model of the document, unless column `valeur_texte` of row `document_long_modele_relecture` in `parametres_outils` (or else `DOCUMENT_LONG_MODELE_RELECTURE`) names another one.

| Variable | Default | Role |
| --- | --- | --- |
| `DOCUMENT_LONG_RELECTURE` | `1` | `0` turns proofreading off |
| `DOCUMENT_LONG_RELECTURE_PAGES_MIN` | `1` | target pages from which the document is proofread |
| `DOCUMENT_LONG_RELECTURE_ESSAIS` | `2` | attempts per call |
| `DOCUMENT_LONG_REECRITURES_MAX` | `8` | chapters corrected at most |
| `DOCUMENT_LONG_REECRITURE_PART_MIN` | `70` | minimum share of words kept, in percent |

### What the writing model receives

When the document has a memory (chapter outlines, style sheet, fact sheet or summaries), the prompt has a stable part followed by a chapter part (`core/document_long_consigne.py`). Stable: brief, files, style sheet, style reference (by default the start of the first chapter), plan with the role of each chapter. Chapter part: outline of the current chapter and its neighbours, fact sheet, summaries of what is written, end of the previous chapter. Above the maximum size, distant items are shortened; the fact sheet never is. A document without memory keeps the former prompt. The stable part is marked for caching with Claude; other providers cache it on their own.

A reply cut off by the provider is detected: the unfinished last line is asked again in full, then joined back. If the final file is too short, only the chapters that are too short are reopened. A chapter that reached its planned length is never reopened. The structure is enforced by code (`core/document_long_structure.py`): subsections already written are discarded, pitfalls, further reading and sources are merged once at the end of the chapter, duplicate titles are removed, numbering is done at assembly (documents only, not slides). A subsection added later is moved before the closing parts, a `$$` formula left open is closed at assembly, and a preliminary first chapter (detailed plan, preface) is not numbered.

| Variable | Default | Role |
| --- | --- | --- |
| `DOCUMENT_LONG_CONSIGNE_MAX` | `60000` | prompt characters, the person's files excluded |
| `DOCUMENT_LONG_VOISINS` | `1` | neighbouring chapters detailed on each side |
| `DOCUMENT_LONG_REFERENCE_AUTO` | `2000` | characters of the first chapter used as style reference |
| `DOCUMENT_LONG_SORTIE_MAX` | `32000` | maximum output tokens per reply |
| `DOCUMENT_LONG_MOTS_PAR_REPONSE` | output / 4 | maximum words asked per reply |
| `DOCUMENT_LONG_LIMITES_MODELES` | - | per-model setting, JSON: `{"model": {"tokens": 4096, "mots": 1000}}` |

Text chat with Claude now uses the same output limit as the tool loop (64,000 tokens by default) instead of 4,096.

### Page count in the normal tools
`generer_document_word` and `generer_document` accept `pages_demandees`: on the final call the server counts the real pages and tells the AI how many are missing.

### Layout
Options `orientation`, `marges_cm`, `taille_police_pt`, `interligne` (kept when a document is continued). Markdown blocks closed by `:::`: coloured boxes (`:::info`, `:::astuce`, `:::attention`, `:::danger`, `:::succes`, `:::definition`, `:::exemple`, `:::encadre <hex colour>`), full band (`:::bandeau`), columns (`:::colonnes 2|3` with `|||` between columns). In Word, columns are continuous sections and boxes are paragraph shading with a left bar.

### Nothing left as raw code (core/normalisation_document.py)
Before building, the markdown is cleaned: LaTeX environments (`align`, `equation`, `gather`...) become display formulas, LaTeX text commands (`\textbf`, `\section`, `\item`) become markdown, task lists, `==highlight==` and common HTML (`<br>`, `<sub>`, `<sup>`, `<div>`, `<b>`) are converted. Formulas now also work inside headings, bold and italic text. Code blocks are never touched.

### Real footnotes and watermark (20/12/2026)
- **Footnotes** (`core/notes_bas_de_page_word.py`, `extraire_notes` in `core/normalisation_document.py`): `[^name]` in the text and `[^name]: text` on its own line become real Word footnotes (`word/footnotes.xml`, styles `footnote text` and `footnote reference`, separators declared in the settings). Word numbers them by itself. A name used twice (one `[^1]` per chapter in a long document) binds each call to the nearest definition that follows it, otherwise the last one before it. A call without definition stays as typed, a definition without call is dropped, and the tool reports both. When a document is continued, new notes continue the ids of the existing part. Code blocks and inline code are never touched. PDF and Markdown keep superscript numbers with the list at the end.
- **Watermark** (`core/filigrane_word.py`, option `filigrane` of `generer_document_word`): a text shape in the header of the first section, diagonal and behind the text, as Word's Insert > Watermark does. Later sections share that header, so every page has it, cover page included. 40 characters at most. Given on the first call only, kept when the document is continued. Settings in `PARAMETRES["filigrane"]` (color, opacity, rotation, size). Not available in `generer_document_long` for now.
- Tests: `python -m pytest tests/test_notes_filigrane_word.py`

Tests: `python -m unittest test_document_long -v`

## Visual languages: `langage` (21 December 2026)

Word and PDF share the catalogue of `core/langages_documents.py` (same names as the presentations, so a deck, a Word and a PDF on one subject can share an identity). A language changes the structure of the page, not only the colors: headings (rule, vertical bar, band, filet above, centered, plain), document title, cover page (thick rule, left, centered, banded, framed), tables (thin lines, filled header, grid, very light), quotes (bar or tinted background) and the running header (rule or none).

| Language | What changes |
|---|---|
| `classique` | rule under the headings, thick-rule cover page, thin-line tables (the original look) |
| `editorial` | rule above headings, centered title, centered cover, very light tables, no header rule |
| `moderne` | headings on a colored band, title band, banded cover, tables with a filled header |
| `entreprise` | vertical bar before headings, left-aligned cover, tables with a filled header |
| `magazine` | underlined headings, title band, left cover, grid tables, quotes on a tinted background |
| `epure` | no ornament on headings, centered cover, very light tables |
| `vivant` | bar before headings, centered title, framed cover, filled table headers, tinted quotes |
| `solennel` | centered headings, framed cover, grid tables |
| `grille` | Swiss style: large title aligned left, big part numbers in a wide left margin, horizontal rules |
| `revue` | magazine layout: serif, centered italic headings, drop cap and two columns for long prose, large quotes (no drop cap in PDF) |
| `dossier` | technical file: plain cover, notice and signatures page, numbered parts, full grid tables |
| `rapport` | Word: designed template (`modeles_documents/rapport.docx`), solid colour cover, tables with a filled header. Only used on request |

`grille`, `revue` and `dossier` (27 December 2026) are composed in `core/styles_composes_word.py`. Part numbers are automatic Word numbering, left out when a heading already carries its own number.

- **Word:** `_habiller_langage` and `_habiller_titre_de_garde` in `core/generation_word_riche.py` write real styles (headings, title, quote) and direct formatting on the cover, so everything stays editable in Word.
- **PDF:** `core/langages_documents.py` (`css`) adds CSS rules after the original ones. The classic language adds nothing.
- **Choice (27 December 2026):** the model always passes `langage` for a new document, otherwise the tool refuses. Nothing is drawn from the title. A continuation keeps the language kept in the file properties (Word) or in the stored source (PDF); a document made before this feature stays `classique`.
- **Three cards** (`core/cartes_styles.py`): card 1 is a style that varies, chosen by the model. Cards 2 and 3 are imposed: `grille` then `dossier` for Word, `magazine` then `moderne` for PDF. `revue` (Word) and `classique` (PDF) belong to the styles that vary.
- **Free mode:** only when the person asks for more variety after a first delivery, the model builds the file itself in the sandbox. Never first.
- **Tests:** `tests/test_langages_documents.py`.

## Cover page, tables and table of contents

- **Cover page** (`core/page_de_garde_word.py`): large title in the upper third, subtitle, author and date at the bottom. The visual language picks the layout. Paragraphs only, so the text stays editable.
- **Tables** (`core/tableaux_word.py`): full usable width, each column sized from its content.
- **"info" callout:** the accent color of the document. Tip, success, warning and danger callouts keep their color.
- **Table of contents:** with 8 entries or fewer, it shares its page with the start of the text.

## "rapport" template and charts

- **"rapport" template** (`core/modele_rapport_word.py`): the cover and the styles come from `modeles_documents/rapport.docx`, recoloured with the document colours. `scripts/construire_modele_rapport.py` rebuilds that file.
- **Charts** (`core/graphiques_word.py`): a `:::graphique colonnes Title` block (or `barres`, `ligne`, `camembert`) followed by a table and closed by `:::` becomes a real, editable Word chart with a numbered caption.
- **Tests:** `tests/test_modele_rapport_word.py`, `tests/test_graphiques_word.py`.

## Token measurement

Each call that writes a long document leaves a `[USAGE]` line in the logs, with the document id and chapter number: input, cache read and output tokens. `python scripts/mesurer_document_long.py` estimates, offline, the volume sent to the model for 20 to 300 pages.

## Recherche web et images dans les longs documents

Le modèle choisi par la personne fait tout. Pendant qu'il écrit un chapitre, il reçoit deux outils (recherche web
Tavily, recherche d'images) et les appelle quand il en a besoin, au plus `DOCUMENT_LONG_RECHERCHES_MAX` fois (6).
Un modèle qui ne sait pas appeler d'outil dit lui même quoi chercher avant d'écrire. Les résumés sont faits par ce
même modèle. `DOCUMENT_LONG_SOURCES=0` coupe la recherche. Code : core/document_long_sources.py.

## Reliability of boxes, formulas and page breaks (1 January 2027)

- Inside a box, the indent is added to the list indent: bullets and numbers stay on the coloured background (`core/mise_en_page_word.py`).
- An empty formula is never inserted. An unreadable formula stays as text, without `$$`, and the model is told. `\tag` numbers are kept, including in an `aligned` environment.
- Before delivery, empty structures that Word rejects are removed, then the file is checked (`core/controle_fichier_word.py`).
- Two columns (`revue` style or `colonnes:2` requirement): boxes, lists and short formulas stay in the columns. Main headings, abstract, tables, images, code and long formulas take the full width.
- A page break is not repeated and is not kept at the end of the document. A very long table of contents only lists the top levels.

## Long document: checks after assembly

The rendered pages are measured (no model looks at them). Only the blocks at fault, and those holding a forbidden phrase, are rewritten, in a single pass; what remains is reported to the person. The long document also gets the precise requests, header, watermark, extra PDF and an editable draft. Settings: `DOCUMENT_LONG_CONTROLE` (`0` stops the rewrites), `DOCUMENT_LONG_CONTROLE_CHAPITRES_MAX` (`5`).

Long presentations also carry speaker notes, native charts, images, the person's template, transitions and colour palettes. The chat model passes what the writer cannot see through `matiere` and `images`.
