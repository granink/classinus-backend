# MCP and connectors

[English version] · [Français](MCP_ET_CONNECTEURS.fr.md)

Classinus uses MCP at two levels: internal servers consumed by its own engines, and public servers that an external client can connect to using the user's identity.

## MCP servers exposed by the API

Mounts are configured in `api/main.py`. Current paths include:

| Path | Purpose |
|---|---|
| `/mcp/generation` | generation tools used by the application |
| `/mcp/execution-code` | code execution |
| `/mcp/video` | video tools |
| `/mcp/github` | GitHub tools |
| `/mcp/netlify` | Netlify tools |
| `/mcp/public` | public MCP server for document resources |
| `/mcp/espace` | public MCP server for the user's space |

Verify paths, transports, and security settings in `api/main.py` and the `core/serveur_mcp_*.py` modules.

## The Claude connector

Address: `https://mcp.classinus.com/mcp` (routed internally to `/mcp/espace`, `core/aiguillage_hote_mcp.py`). The server announces itself as Classinus, with its icon and instructions asking to read the matching skill before acting (`core/identite_connecteur.py`).

- **Tool names**: the same as inside Classinus, with no prefix. Every tool has a readable title in French and English.
- **Skills**: `gerer_skill` gives personal skills and, among official skills, only those in `SKILLS_CONNECTEUR` (Word, Excel, PowerPoint, PDF, skill creation), under a French and English name, with their files. Document tools say which skill to read. These official skills are also declared as MCP resources (`skill://classinus/...`).
- **Public catalog**: the grouped tools `gerer_entree_catalogue_public`, `gerer_dossier_catalogue_public`, `gerer_comportement_public`, stars and comments.
- **Not on the connector**: memory, chatting with Classinus, and `generer_document_long` (tied to a conversation and to the model picked inside Classinus).

## Documents from an external client

A client connected to `/mcp/espace` can create a Word or PowerPoint file and edit it, with the same tools as Classinus. Image search, PDF files, Excel workbooks, LaTeX files and work on existing PDFs (merge, split, rotate, fill) are opened the same way. Those tools are opened one by one through the `outils_exposition_externe` table (`core/exposition_externe.py`). The `voir_rendu_document` tool (`core/outils_voir_rendu_espace.py`), always present, shows it a page or slide of the file as an image so it can check the result. It uses neither a code execution workspace nor another model.

## Public MCP and authentication

The public `/mcp/public` and `/mcp/espace` servers rely on Supabase OAuth as described in `core/mcp_auth_public.py`. The token presented by an external client is verified before its calls are associated with an account.

Public configuration uses, among other values, `URL_RESOURCE_SERVER_PUBLIC` and the OAuth callback URL. Enabling OAuth 2.1 / Dynamic Client Registration in Supabase is an operational prerequisite separate from the code. Check [`RAILWAY_DEPLOY.md`](./deployment/RAILWAY_DEPLOY.md) and the Supabase dashboard before activating a new instance.

## App connectors seen from Claude

The `demander_outils` tool of `/mcp/espace` shows the apps the person connected in Classinus (accounts and custom servers), their tools and the permission chosen in Classinus (allowed, ask first, blocked). The permission is computed with the same function as the Classinus conversation. The rule is generic: every server of the registry that is not an internal Classinus tool is a connector (`core/pont_connecteurs_claude.py::SERVEURS_INTERNES`). This tool only reads. The `utiliser_outil` tool runs a tool only when it is set to allowed: a blocked tool is rejected with the advice to allow it in Classinus, and nothing runs if the permissions cannot be read. The `utiliser_outil_avec_accord` tool runs the tools set to "ask first": it is declared as sensitive, so Claude asks the person for approval before the call and shows the targeted tool and its parameters. A blocked tool runs through neither of the two.

The confirmation is shown by Claude, not by Classinus. In the connector settings on Claude, `utiliser_outil` can be set to always allow (Classinus only runs allowed tools through it), while `utiliser_outil_avec_accord` must stay on ask: otherwise the Classinus "ask first" setting no longer triggers any question.

**Read or write.** One rule applies to every connector: a tool is a write until it is recognised as a read, from the first word of its name (`core/registre_outils.py::est_outil_sensible_serveur_personnel`). The conversation, the permissions page and the bridge follow the same rule, so blocking the read or write category covers exactly the same tools everywhere. Tools of a custom server ask by default. Every connector in the registry must have its permission settings (`core/permissions_outils.py`), which `tests/test_classement_connecteurs.py` checks.

## Account connectors

Connection routes are organized in `connexions/` and `api/connexions*`. The backend manages OAuth start, status, and completion flows. Account tokens must remain server-side and be stored separately by user and provider.

Providers referenced by the code and migrations include Notion, GitHub, Higgsfield, Vercel, Railway, and Supabase. Availability depends on OAuth configuration and applied migrations.

## Tool discovery for a chat message

Before a message reaches the model, the backend builds the tool catalogue (`lister_outils_autorises_pour_agent` in `core/mcp_tools.py`). All active servers are queried at the same time, not one after the other, so the wait is that of the slowest server and no longer the sum of all of them. Reading the user's connection to each service (one database read each) is part of this step: with twelve services the user has not connected, it used to cost about 3 seconds before the first model call.

The catalogue keeps the order of the registry. A server that fails or that the user has not connected is skipped without affecting the others. The number of servers queried at once is set by `MCP_DECOUVERTE_PARALLELISME` (16 by default). This follows the standing rule in `CLAUDE.md`: the chat answer never waits for anything it does not need.

Custom MCP servers added by the user follow the same rule. A message never waits for them: a list already in memory is used at once, even when it is out of date, and its refresh runs in the background. A server with no list in memory yet is absent from that one message and available from the next one, as soon as its discovery ends. `MCP_PERSO_ATTENTE_CHAT_SECONDES` (0 by default) sets how long a message may wait. The tools screen keeps a short wait (`MCP_PERSO_ATTENTE_INTERFACE_SECONDES`) because it needs the list to display.

Custom MCP servers keep their connection open between tool calls. A call used to open a fresh connection, redo the handshake (`initialize`) and close it. Now one connection is kept per person and per server (`connexions/mcp_connexions_reutilisees.py`) and reused until it has been idle for `MCP_PERSO_CONNEXION_INACTIVITE_SECONDES` (300 by default), with at most `MCP_PERSO_CONNEXIONS_MAX` (200) open at once, the oldest idle one leaving first. A server that keeps state between two calls (an open browser, a loaded project) now keeps it. Connections never cross between people. The server is still re-read before every call, so a removed, turned-off or disconnected server is never called, and any change made through the API closes its connections at once; a changed address or token does the same on the next call. A call that is interrupted (Stop button, timeout) or that fails on the connection throws its connection away, because the server state is unknown: the next call starts on a fresh one, as before. The only call replayed automatically is one the server refuses with "Session terminated" on a reused connection, before it ran anything. Connections live on their own event loop in a separate thread, because a session must stay on the loop that opened it. `MCP_PERSO_CONNEXIONS_REUTILISEES=0` goes back to one connection per call.

The chat path also keeps a small background helper, `core/taches_fond.py`. Writes that do not decide the answer (for now, the list of tools kept for a conversation, `outils_retenus_conversation`) are queued there instead of being awaited. Writes that share a key (here the conversation) run one after the other in the order they were launched, so an old value never lands after a newer one. An error in such a write only goes to the logs. The same goes for saving the person's question: `_enregistrer_question_en_fond` writes it in the background and returns a future, and `_sauvegarder_echange` reads the row id only at the end of the turn, once the answer is already gone (after 20 seconds without an id, the question is saved together with the answer, as it was before). The agent's display name (`_nom_agent`) follows the same rule: it is loaded for every agent at server start, kept in memory for ten minutes, and refreshed in the background; a known name is served at once even when out of date, and a failed refresh never erases it. The person's tool permissions (table `permissions_outils`: allow, ask, block) are read in the background from the start of the turn, in a single read, and awaited only when the model asks for a tool (`AutorisationsDuTour`, which serves every method of the `Permissions` object). This is not a cache: it is a security gate, so it is read again on every turn and a changed or withdrawn setting never serves the next one; on a failure the settings are empty and the defaults apply (reads go through, writes ask for confirmation again). The Vultr model catalog check (`resoudre_identifiant_vultr`) follows the same rule: the known list is served at once even after its ten minutes, its refresh runs in the background (one at a time), and it is read once at server start; only a first read with no known list waits for the network. The list of a person's custom servers (table `mcp_personnalises`) is read once per message instead of three times: the tool list, the categories and the states share the same rows, kept for 30 seconds (`MCP_PERSO_CACHE_SERVEURS_SECONDES`) and refreshed in the background. Any change made through the API (add, setting, on/off, delete) clears the entry at once. Running a tool still re-reads the server and refuses one that was removed or turned off, so a slightly old list bypasses nothing. The permanent authorizations are not part of this cache.

Preparing on arrival: the first signed-in request of a series (the app sends about a dozen when it opens) starts, in the background, what the next chat message will read (`core/prechauffage_arrivee.py`, hooked in `api/auth.py`): the person's custom MCP servers and their discovery, and the state of their connections. It never delays the request that triggers it, never runs for the chat request itself, never touches the permanent authorizations, and a person is prepared at most once every 120 seconds (`PRECHAUFFAGE_DELAI_SECONDES`). The connection state is served even when up to 10 minutes old and refreshed in the background; connecting or disconnecting a service clears it at once, and a refresh already running cannot put the old state back.

Tests: `tests/test_decouverte_outils_parallele.py`, `tests/test_mcp_perso_sans_attente.py`.

## Tool call timeout

Every MCP tool call has an **idle timeout**: 60 seconds by default (`DELAI_OUTIL_DEFAUT_SECONDES`), which the model can extend itself with the optional `delai_max_secondes` parameter, up to `DELAI_OUTIL_MAX_SECONDES` (600). The code that waits for the call is `_appeler_avec_delai_et_arret` in `core/mcp_tools.py`.

A server that sends MCP progress notifications (`notifications/progress`, for a call that carries a `progressToken`) resets the timer at every notification, so a long tool that reports its progress is no longer cut after 60 seconds while it is still working. The client passes a `progress_callback` to `call_tool` (`core/suivi_progression_outil.py`), for the built-in servers and for custom servers, including their reused connections. A total cap, `DELAI_OUTIL_TOTAL_MAX_SECONDES` (1800, never below the call's own timeout), still bounds the call, so a server that sends progress without ever finishing cannot hold it forever. A server that sends no progress keeps the previous behavior: the call is cut when its timeout ends. The Stop button always wins over all of this.

Tests: `tests/test_delai_outils_progression.py`.

The call to code execution and the browser has its own transport delay (300 seconds by default, `CLASSINUS_EXECUTION_CODE_DELAI_APPEL_SECONDES`): the box can take 60 seconds to start and the command can then run for 180 seconds. The other internal tool durations are listed in `docs/GENERATION_EXCEL_LATEX.md`.

## Custom servers: authorizing non-sensitive tools at once

Every tool of a server added by the user (`custommcp_` prefix) asks for confirmation, because an arbitrary external tool has no reliable read-only convention. Since 17 November 2026 the user can authorize, once per server, all of its **non-sensitive** tools, instead of clicking "Always allow" on each one (a server can expose dozens).

- **Setting.** Column `autoriser_non_sensibles` (boolean, default `false`) of `mcp_personnalises` (migration `2026_11_17_mcp_perso_autoriser_non_sensibles.sql`). Set from three places: a checkbox when adding a server (`autoriser_non_sensibles` in `POST /api/mcp-personnalises`), a checkbox on the confirmation card of a non-sensitive tool (`toujours_autoriser_serveur` in the resume body of the chat), and a switch in the server panel (`POST /api/mcp-personnalises/{id}/autorisation-non-sensibles`). The server must belong to the user.
- **What is non sensitive.** The server declares the tool read-only (`readOnlyHint: true`), or, when the server says nothing, the tool name starts with a reading verb (`get`, `list`, `search`, `fetch`, `read`, `describe`, `find`, `show`, `view`, `lookup`, `count`, and their French equivalents). `query` and `check` are not in the list. A server that declares `readOnlyHint: false` always wins over the name. A tool unknown to the running process is treated as sensitive. The decision is made at discovery (`_est_non_sensible` in `connexions/mcp_personnalises.py`).
- **Effect.** `charger_autorisations` adds one marker per authorized active server (`custommcp_auto:<6 characters of the server id>`, never stored in `autorisations_outils_permanentes`). `_est_outil_sensible` skips the confirmation only for a non-sensitive tool of such a server. Sensitive tools keep the per-tool "Always allow" button.
- **Failure mode.** If the setting cannot be read (outage, column missing), confirmation is asked as before.
- Tests: `tests/test_mcp_perso_autorisation_non_sensibles.py`.

## Document cards in an external client

When a document created from `/mcp/espace` is finished, Claude calls `montrer_documents` with the final links: the person sees one card per file (the same as in Classinus: preview, title, description, “Choose this one”) instead of links. A presentation opens in the Classinus reader: thumbnails, zoom, present, download, then colors once a version is chosen. Other formats open through their link. No card appears while the model is still building and fixing the file.

- Page: `ecrans_mcp/documents.html`, built from `ecrans_mcp/documents/` with the real frontend components: `npm install` then `FRONTEND=/path/to/classinus-frontend npm run build` (the frontend needs its dependencies installed). Rebuild it when the card or the reader change in the frontend. `remplacements.tsx` plugs these components into the connector tools.
- Server side: `core/ecran_presentation.py`. Tools reserved for the page: `ecran_presentation` (file in chunks), `ecran_carte` (image and text), `ecran_couleurs`.
- Words added by the page: `textes_ecrans` table (French and English).
- The instruction to call `montrer_documents` is appended to the results of the document generation and edit tools, for external clients only.

## Interactive widgets (MCP-UI and MCP Apps)

An MCP tool can come with an interactive widget (Higgsfield, for example). The backend reads it in `core/ressources_ui.py` and sends it to the frontend as a `ressources_ui` event, separately from the text result, which stays as the fallback. The frontend shows it in an isolated iframe.

A server can announce a widget in two ways, and both are handled:

1. **In the tool result.** A content block whose URI starts with `ui://`. If the block has no content, the backend reads it with `resources/read` on the same session.
2. **On the tool definition (MCP Apps).** The field `_meta.ui.resourceUri`, returned by `tools/list`, with no `ui://` block in the result. The backend keeps this address in the tool's route (`widget_ui_uri`), built from the cached catalogue, so there is no extra network call per tool. After the call, it reads the content with `resources/read`. A `ui://` block present in the result takes priority, and an error result never shows the declared widget.

Rules that apply to both:

- Rendered types: `text/html` (including `text/html;profile=mcp-app`) and `text/uri-list`. Other types are ignored and the text remains.
- Size and count are capped (`CLASSINUS_MCP_UI_HTML_MAX_OCTETS`, `CLASSINUS_MCP_UI_MAX_PAR_RESULTAT`) and the content read has a timeout (`CLASSINUS_MCP_UI_DELAI_LECTURE_SECONDES`).
- The feature can be turned off with `CLASSINUS_MCP_UI_ACTIF=0`. Without a widget, a tool result is never modified.
- Servers added by the user (`connexions/mcp_personnalises.py`) do not display widgets yet.
- The frontend lets a widget open a link, change its height, or call a tool (see below). `resources/read`, `ui/message`, `prompt` and `intent` are refused.

### Tool calls from a widget

A widget can call tools (`tools/call`). It never reaches the MCP server itself: the frontend relays the call to `POST /api/widgets/appel-outil` (`api/widgets_outils.py`, rules in `core/widgets_appel_outil.py`). Each widget carries `outil_source`, the exposed name of the tool that displayed it (added by `marquer_source` when the `ressources_ui` event is emitted).

- **Same server only.** The requested tool must share the server prefix of `outil_source` and the same address in the user's routing table. Servers added by the user, phone-app tools and internal tools are never relayed.
- **Same sensitivity as the chat.** `cle_autorisation_appel` decides. A read (`get_`, `list_`, `search_`...) runs at once. Any other action, such as starting a generation that costs credits, returns `{"statut": "confirmation_requise"}`; the frontend shows the chat's confirmation card and sends the call again with `approuve=true`. "Always allow" reuses `autorisations_outils_permanentes`. Confirmed actions are written to the action journal (`outils.widget_appel_confirme`).
- **Result.** Returned to the widget as text, without internal envelopes. Rate limit: 60 calls per minute and user.
- **Errors.** Stable codes `WIDGET_APPEL_REFUSE`, `WIDGET_OUTIL_INTROUVABLE`, `WIDGET_APPEL_ECHEC` (French and English in `core/erreurs.py`).
- Known limit: only the text of the result is returned, not `structuredContent`.

Tests: `tests/test_ressources_ui.py`, `tests/test_widgets_appel_outil.py`.

## Add an integration

1. Review the OAuth or MCP protocol documented by the provider.
2. Add the connection flow and identity verification in the backend.
3. Store tokens server-side with strict per-user isolation.
4. Add the required migrations and verify access policies.
5. Add tests for connection, refresh, and failure cases.
6. Expose the tool to the AI engine only after verifying permissions and sensitive-operation controls.

## Code execution tool: pushing to GitHub and publishing a page

Added on 4 December 2026. Two actions of `gerer_execution_code` (`core/outils_execution_code.py`) give Classinus the same abilities as a coding assistant with a workspace:

- **`pousser_github`** (`core/push_workspace_github.py`): sends everything that changed in a repository cloned in the workspace to GitHub **in one commit**, after one confirmation. The backend reads the changed files from the clone and calls the GitHub Git Data API (blobs, tree, commit, reference) with the OAuth token of the connected person. The token never enters the workspace. Parameters: `path` (clone folder), `repo`, `branch`, `mode` (`direct` or `branche_pr`), `commit_message`. In `direct` mode, the push is refused if the branch moved since the clone, so parallel work is never overwritten. Secret files (`.env`, private keys) are never pushed. Limits come from the execution configuration in the database (`max_files_per_push`, `max_push_bytes`, `max_push_file_bytes`), with fallbacks in the module.
- **`publier_page`** (`core/publication_page_workspace.py`): publishes an `.html` page of the workspace and returns a public link served by Classinus itself, through the existing link sharing (`core/partages_visuels.py`, page `/partage/<id>`). No platform key and no third-party account are needed. Local stylesheets, scripts and images are inlined into the page. Other `.html` pages reached by relative links are embedded in the same document (`#dj-pages` JSON tag, limit `PUBLICATION_PAGES_MAX`, 30 by default): the browser switches pages and sections (`#...`) inside the link. The share remembers its conversation and source page (`source_conversation_id`, `source_chemin` columns): after each `write_file`, `edit_file`, `run_code` or `run_command`, the site is republished at the same address automatically (`republier_conversation`). Passing the `share_id` still forces an update. The public route `GET /api/partages-visuels/<id>/version` returns the link version: open pages re-read it to reload themselves. The link base address can be set with `URL_SITE_PUBLIC` (default `https://classinus.com`). With `DOMAINE_SITES` set (e.g. `classinus.com`), a valid link name becomes the address `https://<name>.classinus.com` (names such as `www`, `api`, `staging` are reserved, see `NOMS_RESERVES`; CORS accepts these addresses, `core/origines_cors.py`); the frontend rewrites the subdomain root to `/partage/<name>` (`vercel.json`) and needs `NEXT_PUBLIC_DOMAINE_SITES`. Check before publishing (`core/controle_page_site.py`): the assembled page is opened by the browser of the sandbox on a phone and on a computer; the model receives the screenshot and the defects. Horizontal overflow, a missing file, a missing viewport tag or a JavaScript error holds publication while the model keeps making progress: a new hold only happens when the measured defects differ from those of the previous hold, up to `PUBLICATION_REFUS_MAX` holds (6, a safety ceiling). When the model stops progressing (same defects twice in a row) or reaches the ceiling, the page goes online anyway and the model is told to say clearly which defects remain (19 December 2026). Timeout: `PUBLICATION_CONTROLE_DELAI` (90 s). Dark theme (18 December 2026): by default the site follows the visitor's own device theme and carries a light/dark button so the visitor chooses for themselves; Classinus does not impose its own theme on it. If the page code says it handles dark (`light-dark()`, `prefers-color-scheme: dark`, `color-scheme` with `dark`), the check adds a dark capture (second image and second automatic reading, file `apercu-sombre.jpg`), measures text contrast (below 2 to 1, publication is held) and also holds publication when there is no light/dark button. A single-theme site is not concerned. The design method is attached to the first `.html` page written. Heavy images are reduced to WebP until the page fits in a link (files read up to `PUBLICATION_IMAGE_LECTURE_MAX`, 15 MB).
- **Links and products** (`core/brouillons_produits.py`): every new Classinus link is also kept in My products as unpublished, and gets a name (`/partage/<name>`) its owner can change (`PUT /api/partages-visuels/<id>/nom`). The link by identifier keeps working.

**One action at a time per workspace** (27 December 2026, `core/verrou_workspace.py`): the lock is a one minute lease, renewed while the server is working, so a redeploy no longer blocks the conversation. An action that finds the workspace busy waits for its turn for up to 75 seconds before being refused.

Both actions are in `OUTILS_SENSIBLES`, so they always ask for confirmation.
