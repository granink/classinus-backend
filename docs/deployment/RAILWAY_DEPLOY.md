# Railway deployment configuration snapshot

[English version] · [Français](RAILWAY_DEPLOY.fr.md)

> **Historical snapshot, not live infrastructure status.** This checklist preserves a previous inspection of the Railway `web` service (project `adequate-joy`, domain `web-production-16d21.up.railway.app`) and the source code at that time. The exact date of the dashboard snapshot is not recorded here. It does not establish that Railway currently hosts production or that these variables are still configured. Verify every item in the current dashboard before using it.

At the time of the original inspection, Streamlit had been removed and the inspected Railway project used one FastAPI service (`api/main.py`) built with Railpack (`railpack.json`; no `nixpacks.toml`). Treat that as a dated observation, not proof of the current production topology.

## Environment variables recorded in the historical Railway snapshot

The table below records what the earlier audit observed. It is not a live query and may no longer match the Railway dashboard.

| Variable | Used by |
|---|---|
| `SUPABASE_URL` | Entire project (13 files) |
| `SUPABASE_SECRET` | Entire project (13 files) |
| `GROQ_API_KEY` | `core/main.py`, `core/proactivite.py`, `core/generation_audio.py`, `api/uploads.py` |
| `GOOGLE_API_KEY` | `core/main.py` (Gemini fallback), `core/embeddings.py` |
| `NOTION_TOKEN` | `indexers/index_notion.py`, `core/diagnostic.py`, `core/configuration.py` |
| `GITHUB_TOKEN` | `core/main.py`, `core/serveur_mcp_github.py` |
| `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET` | `connexions/oauth_generique.py`, `core/main.py` (per-agent GitHub OAuth connection) |
| `TAVILY_API_KEY` | `core/registre_outils.py` (web search tool) |
| `CLOUDCONVERT_API_KEY` | `core/conversion_pdf.py` (Word/Excel/PowerPoint PDF previews) |
| `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY_PEM_B64` | `core/notifications_push.py` (generated once with `scripts/generer_cles_vapid.py`) |
| `VERCEL_API_TOKEN` | `core/generation_site.py` (deployment of generated websites) |
| `URL_RETOUR_APP` | `connexions/notion.py`, `connexions/oauth_generique.py`, `api/agents.py` (OAuth callback; must match the actual public API deployment URL) |
| `RAILPACK_BUILD_APT_PACKAGES` / `RAILPACK_DEPLOY_APT_PACKAGES` | Native Railpack configuration (see `railpack.json`) |
| `RAILPACK_PYTHON_PLAYWRIGHT_INSTALL` | Set to `1` to install the browser used for animation video rendering (`core/rendu_animation_processus.py`). Railpack no longer does this by default since version 0.35. |

## Optional variable: class-tech tool server URL

- `CLASSTECH_URL_MCP`: full address of the diagnostic MCP server, read by `core/registre_outils.py`. If missing or empty, the default is `https://class-tech.up.railway.app/mcp/diagnostic` (the `class-tech` service in the Granink project). Set it only if the server address changes. On the class-tech side, `MCP_HOTE_PUBLIC` must contain the public host; otherwise the server rejects calls as DNS-rebinding protection.

## Optional variables: OpenRouter (free models router)

- `OPENROUTER_API_KEY`: OpenRouter key, read by `core/fournisseurs_llm.py` for the `openrouter/free` model of the model picker (a router that picks a free model at random for each request, tool calling included). Set it only on the server, never in the frontend. Without any OpenRouter key (this one or a numbered one below), the OpenRouter provider silently disappears from the picker, like any provider without its key. This variable was previously listed as unused (old embeddings route); it is read again since 11/12/2026.
- `OPENROUTER_API_KEY_1`, `OPENROUTER_API_KEY_2`, and so on (since 12/12/2026): more OpenRouter keys, as many as you want, rotated by `core/rotation_cles_openrouter.py`. Adding or removing a variable is enough, no code to change. `OPENROUTER_API_KEY` without a number still works and comes first, then the numbered keys in numeric order (gaps do not matter). The first key that is not set aside is used. When OpenRouter refuses a call because of the key itself (account limit reached, credits used up, invalid key), the key is set aside and is not tried again until its limit resets: the time OpenRouter announces, otherwise 00:00 UTC, when the daily free limits reset. An invalid key stays set aside until the server restarts. A refusal that comes from the model's upstream provider (a busy free model) never sets a key aside. The state lives only in the server's memory, so a restart puts every key back in play. Keys from the same OpenRouter account share the same limits: use keys from different accounts.
- When every key is set aside, the message is replayed on the first other model of the picker that the person is allowed to use (`api/chat.py`, `_modele_de_repli`), as long as nothing has been written yet and no tool has run. The saved message records the model actually used. With no other model available, the usual error is shown.
- `OPENROUTER_BASE_URL`: optional override of the OpenRouter address (default `https://openrouter.ai/api/v1`).

Before using it, run `migrations/2026_12_11_fournisseur_openrouter.sql` in the correct Supabase project. Free models are rate limited by OpenRouter, and OpenRouter notes that prompts and completions of free models may be logged by the model provider.

## E2B variable noted in the earlier audit

The note below describes a planned E2B configuration at the time of that audit. Recheck the current provider selection and deployed environment before acting.

- `E2B_API_KEY`: E2B server key, read by `core/outils_execution_code.py`. Configure it only on Railway, never in the frontend.

Before enabling this branch, run `migrations/2026_10_23_execution_code_e2b.sql` in the correct Supabase project and verify that `gerer_execution_code` is enabled in `registre_outils_plateforme`.

The USD 100 cap is an application-level safeguard based on estimated cost. It does not replace a billing limit configured directly with E2B. Classinus does not impose an arbitrary concurrency cap; the E2B account's capacity limits are authoritative.

## Variable recorded as configured but unused at the time of the audit

- `HF_API_TOKEN`: present on Railway, but currently not referenced anywhere in the code. Hugging Face integration is planned but not connected yet. A payment method/card is required to enable it on Hugging Face, and that is not available yet. Leave the variable as it is for now and revisit it when a payment method is available.

## Variables previously identified as unused (recheck before removal)

The earlier code search identified these names as no longer read at that time. Recheck the current branch and deployed environment before removing them:

- `NOTION_PAGE_ID` (replaced by the `agents.notion_page_id` column for multi-agent support).
- `AGENT_ID` (previously a fallback secret before multi-agent support; the app now gets the agent from the authenticated user, not from a URL).

## Railway configuration files in this repository

- `Procfile`: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`.
- `railpack.json`: system apt packages (ffmpeg for video extraction, Pango/Cairo/GDK-Pixbuf for WeasyPrint).
- `requirements.txt`: the single Python dependency file at the repository root.

## Open item recorded in this document

The per-agent subdomain (`son-agent.djiguigne.com`) requires a wildcard DNS record (`*.djiguigne.com`) after the custom domain is connected to Railway. The app would also need to read the agent from the request subdomain instead of the authenticated user. This work has not started.

## Separate video montage service (3 November 2026)

A second Railway service uses the same repository and the `main` branch. It handles video montage only, so the main chat service is no longer slowed down by montage work.

- **Build:** set `RAILWAY_DOCKERFILE_PATH=Dockerfile.montage` on this service. Slow dependencies (ffmpeg, Node, Remotion packages, and the Remotion rendering browser) are installed while building the image.
- **Service variables:** `SUPABASE_URL`, `SUPABASE_SECRET` (the same internal token as the main service), and the main service's R2 variables for video storage. Optional: `MONTAGE_SIMULTANES` (default 2), `MONTAGE_ATTENTE_MAX_S` (default 600).
- **Connection:** set `MONTAGE_VIDEO_URL` on the main service to the montage service's address without a path, for example `http://service-name.railway.internal:8000`. Without this variable, montage runs in the main service as before. Removing the variable is enough to revert.
- Heavy AI tools (Whisper transcription, Demucs separation, Real-ESRGAN) are not included.
- The montage service must also deploy the `main` branch.
