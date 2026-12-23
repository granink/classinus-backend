# Classinus API

[English version] · [Français](API.fr.md)

[English version] · [Français](API.fr.md)

## Entry point

The FastAPI application is created in `api/main.py`. Application routes are mounted through dedicated routers. Exact paths must be checked in the relevant router: this guide describes functional areas rather than duplicating a route list that changes with the code.

The public health endpoint is `GET /health`. `GET /health/me` requires user authentication.

## Exposed domains

| Domain | Main modules |
|---|---|
| Chat and conversations | `api/chat.py`, `api/historique.py`, `api/creations.py` (list of animations and revision sheets found in the history), active-mode, persona, and guide routes |
| Accounts and profiles | `api/auth.py`, `api/profiles.py`, `api/agents.py` |
| Files and documents | `api/uploads.py`, `api/lecteurs.py` (conversion of old Office files for the readers, `core/conversion_office.py`), `api/documents_apercu.py` (rewriting a passage from the Word preview, `core/reecriture_passage.py`), `api/fichiers_r2.py`, `api/fichiers_archive.py`, `api/fichiers_externes.py` |
| Libraries | `api/bibliotheque_utilisateur.py`, `api/bibliotheque_publique.py`, folders, comments, stars, and counters |
| Memory, behaviors, and skills | `api/memoire_eleve.py`, `api/comportements_etudiants.py`, `api/skills.py` |
| Generation and media | `api/generation.py`, `api/higgsfield.py`, `api/rendu_animation.py`, link previews |
| Connections | `api/connexions.py`, `api/connexions_notion.py`, `api/connexions_github.py` |
| Real-time and devices | real-time channel, application-agent channel, Gemini Live, and mobile devices |
| Notifications and reminders | `api/notifications.py`, `api/notifications_push.py`, timers |
| Feedback and moderation | feedback, reports, and audits |

The exact set of mounted routers is listed in the application assembly section of `api/main.py`.

## MCP servers

MCP services are exposed on paths separate from the REST API. Their list and authentication modes are described in [MCP and connectors](MCP_ET_CONNECTEURS.md).

## Add or modify a route

1. Identify the functional domain and existing router in `api/`.
2. Put reusable logic in `core/` rather than concentrating business logic in the router.
3. Apply the appropriate authentication and derive identity from the authenticated context.
4. Add or update the related tests.
5. If the change affects the Supabase schema, add a SQL migration in `migrations/` and apply it to the target environment before relying on it.

## Blog administration (`/api/admin/blog`)

List, read, create and edit articles, and upload a cover image (`POST /api/admin/blog/images`). Two ways in:

- the login of an account whose `profiles.role` is `admin` (the `/admin/blog` page);
- a service key sent in the `X-Blog-Cle` header, compared with the `BLOG_CLE_SERVICE` environment variable, so that a script or a connected tool can publish without a session. With no variable set, the key is refused. It opens these blog routes only.

## Context added from the input bar (`contexte_ajoute`)

Since 6 December 2026 the chat message (`POST /api/chat`) accepts an optional `contexte_ajoute` list: the items a person picked with the `/` panel of the input bar (a skill, a library file, a connector, a connector resource). Since 7 December 2026 they apply to the whole conversation, like a standing mention: the browser sends the list again with every message until the person removes an item, and the server keeps nothing. Only identifiers and display names travel.

- `core/contexte_ajoute.py` turns the list into a short block of instructions appended to the system prompt, like the location. It reads nothing in the database and calls no network: the chat never waits for it. The usual tools (`gerer_skill`, `gerer_document_bibliotheque`, the connector resource reader) check that each item belongs to the person, so an invented identifier gives access to nothing.
- The block tells the model to read a skill, file or resource only if it has not already read it in the conversation, and to keep using it while it is listed. Limits: 20 items per message, 120 characters per name, 2048 per resource address.
- `GET /api/mcp-personnalises/{serveur_id}/ressource?uri=…` returns the text of one resource, to open it in the side reader.
- `GET /api/mcp-personnalises/{serveur_id}/ressources` lists the resources of one connector for that panel. It is called only when the person opens that connector in the panel.
- `GET /api/mcp-personnalises/{serveur_id}/prompts` and `GET /api/applications/{nom}/prompts` (11 December 2026) list the prompt templates (MCP prompts) a custom connector or one of our apps declares, for the Prompts tab. Same rule: called only when the tab is displayed. A server that declares no prompts answers with an empty list. A prompt added to the context is a `prompt` item (`id` is the prompt name, `serveur_id` the connector): the block tells the model to fetch it with `obtenir_prompt` from that connector. For our apps, `lister_prompts` and `obtenir_prompt` are given to the model only when the app's server declares prompts. Clicking a prompt opens it in the reader: `GET /api/mcp-personnalises/{serveur_id}/prompt?nom=...` and `GET /api/applications/{nom}/prompt?prompt=...` (12 December 2026) answer `{texte, description, arguments}`. `texte` is what the server gives without any value (Markdown); a prompt with required arguments answers `texte: null`, since its text depends on the values, and the interface shows its description and arguments instead.
- The guide article of the conversation (table `documents`, `1.6-classinus-utiliser-la-conversation.md`) gets its section 9 from `migrations/2026_12_06_guide_panneaux_contexte_chat.sql`, applied when the branch is merged.
