# Feature availability inventory

[English version] · [Français](FEATURES_STATUS.fr.md)

**Source snapshot: 6 December 2026.** This document describes source-level gates and route registration. It is not a production status report. Live deployment settings, provider credentials, external account balances, database state, and successful end-to-end requests were not checked.

## Status meanings

- **Hidden by default:** the server gate is set to `true`.
- **Conditionally available:** the personal pedagogical setting can reopen the gate.
- **Runtime unverified:** source code and route registration exist, but production behavior was not tested.

## Server-side feature gates

Source of truth: `core/fonctions_desactivees.py`.

| Key | Default gate | Reopened by personal pedagogical mode? |
|---|---|---|
| `bureau` | Hidden | Yes |
| `codes` | Hidden | Yes |
| `modes_conversation` | Hidden | Yes |
| `concentration` | Hidden | No |
| `telephone` | Hidden | No |
| `accessibilite` | Hidden | No |
| `rappels` | Hidden | No |

The server's `FONCTIONS_REVELABLES` list contains only `bureau`, `codes`, and `modes_conversation`. The personal setting is read from `profiles.mode_pedagogique_actif`. The backend therefore does not treat a hidden feature as globally available merely because its routes or modules remain in the repository. The shared public MCP server is different: `retirer_du_serveur_mcp` removes the gated tools at server setup when the global flag is hidden; a per-user Pedagogical mode does not restore tools on that shared public MCP server.

The reminder scheduler in `api/main.py` starts only when `est_desactivee("rappels")` is false. The phone-folder routes are registered behind the `telephone` gate. Bureau, sharing-code, and conversation-mode routers are also registered with their respective gates.

The frontend has its own matching switches in `lib/sectionsMasquees.ts`. `pourquoi_classinus` is frontend-only and has no backend key.

## Programme naming: two different systems

The legacy Programme implementation is isolated under `_desactive_programme/`. Its warning file identifies the old class/subject/chapter system and says not to reuse it.

A separate code-linked notion system remains in the active source:
- `api/programme_notions.py` and `core/programme_notions.py` use the `notions` data set and bind notions to a `code_id`.
- `api/programme_catalogue_public.py` and `core/programme_catalogue_public.py` publish snapshots of those code-linked notions.
- `api/main.py` registers `programme_notions_router` and `programme_catalogue_public_router` behind `_coupe("bureau")`.

The core modules explicitly describe this as separate from the legacy Programme system. These routes are hidden by default with the Bureau gate; the personal pedagogical mode can reopen that gate. The similar names do not mean the isolated legacy files are being imported.

## Code execution and browser availability

The execution provider is selected by `EXECUTION_CODE_FOURNISSEUR` in `core/boites_isolees.py`:

- When the variable is absent or invalid, the provider defaults to `e2b`.
- `EXECUTION_CODE_FOURNISSEUR=docker` selects the Docker boxes and requires `BOITES_URL` and `BOITES_TOKEN`.
- The browser tool is available only in Docker mode and when the box service is configured and reachable.

The existence of `boites_service/`, its README, or its Docker files does not prove that the service is currently deployed. This repository inspection did not check the live Vultr/Coolify service, credentials, quotas, or network reachability.

## Higgsfield integration

- `api/main.py` imports and registers `higgsfield_router`.
- `api/higgsfield.py` contains the Higgsfield generation and status routes, including a `/disponible` check.
- The provider client checks for configured API credentials. A route being registered does not prove that credentials, quota, or provider access are available in production.
- The Marketing Studio cancellation path explicitly avoids claiming a provider-side cancellation when no supported cancellation operation is known.

The frontend repository controls which effects expose a direct Generate action. See `docs/status/FEATURES_STATUS.md` in `classinus-frontend`. Backend route availability must not be presented as proof that every catalog preview is generatable through the product interface.

## Verification boundary

This inventory checks source files only. It does not verify production environment variables, live endpoints, Supabase migrations, provider credits, successful generation, notifications, or the behavior of installed applications. Do not describe those as confirmed without separate evidence.
