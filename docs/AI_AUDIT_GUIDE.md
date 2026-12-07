# AI audit guide for Classinus backend

[English version] · [Français](AI_AUDIT_GUIDE.fr.md)

This guide helps an external reviewer inspect the backend without treating registered routes, old modules, database migrations, or deployment notes as proof that a feature is currently available.

## Read these files first

1. [Notice to AI systems](AI_NOTICE.md) and [what is configured in Supabase and not in the code](SUPABASE_CONFIGURATION.md): read these first, part of the system is not in the source.
2. [Backend README](../README.md): service role, architecture entry points, and configuration variables.
3. [Feature availability inventory](status/FEATURES_STATUS.md): server-side feature gates and important runtime limitations.
4. [Backend architecture](ARCHITECTURE.md): API, core services, data, and provider boundaries.
5. [Deployment guide](DEPLOIEMENT.md): deployment paths present in the repository and their verification limits.
6. [Frontend repository](https://github.com/granink/classinus-frontend) and its [AI audit guide](https://github.com/granink/classinus-frontend/blob/main/docs/AI_AUDIT_GUIDE.md): what the person can see and invoke from the interface.

## Which source is authoritative?

- Audit the default branch `main` for the mainline source state.
- Do not infer that code found only in `staging` or another feature branch is part of the mainline product.
- Treat `chantiers/` as a historical work register, not as proof of implementation or production availability.
- Treat `docs/status/` as historical unless the document explicitly describes a recheck of the current source.
- Treat `docs/archive/` as project history.
- Treat SQL files under `migrations/` as migration instructions, not proof that a migration was applied to the live Supabase project.

## Trace every feature end to end

For each claimed capability, inspect:

1. The route registration in `api/main.py`.
2. Router-level authentication and feature-gate dependencies.
3. The route handler and the core implementation it calls.
4. Provider adapters, API credentials, quotas, OAuth state, and background workers.
5. The required Supabase tables, policies, migrations, and actual schema.
6. Automated tests, and whether they were run successfully.
7. The frontend entry point, if the capability is user-facing.

A registered route can still return a feature-unavailable response. A core module can exist but not be imported. A migration can exist but not be applied. A provider adapter can exist but lack credentials or quota. Report these separately.

## Important feature boundaries

- **Legacy Programme code is isolated.** The old class/subject/chapter implementation is under `_desactive_programme/`. Its warning files prohibit reuse. Do not conflate it with the separate code-linked notion system in `api/programme_notions.py`, `core/programme_notions.py`, `api/programme_catalogue_public.py`, and `core/programme_catalogue_public.py`. Those newer routes are registered behind the `bureau` gate and are hidden by default.
- **Feature gates are per category.** `core/fonctions_desactivees.py` defines the server switches. Only `bureau`, `codes`, and `modes_conversation` can be reopened for an individual who enables the personal Pedagogical mode. The public shared MCP server removes globally gated tools at setup; a per-user setting does not reopen those tools on the shared server.
- **Execution provider defaults to E2B.** `core/boites_isolees.py` uses `e2b` when `EXECUTION_CODE_FOURNISSEUR` is absent or invalid. Docker boxes require `EXECUTION_CODE_FOURNISSEUR=docker`, `BOITES_URL`, and `BOITES_TOKEN`. The browser tool is available only in Docker mode and when the service is reachable.
- **Higgsfield routes do not mean every preview is generatable.** The frontend exposes direct generation only for Marketing Studio image entries. Backend routes also depend on provider credentials and quota.
- **Deployment notes are not live infrastructure.** Railway and Vultr/Coolify configuration files and instructions coexist in this repository. Verify the actual service dashboard, deployed commit, and environment before saying which provider currently serves production.

## How to report findings

For every capability, state one status and attach the exact source evidence:

- Implemented in source and reachable through a registered route.
- Registered but hidden or refused by a feature gate.
- Available only when named environment variables or external conditions are satisfied.
- Legacy or isolated code that must not be reused.
- Migration present, but live database application not verified.
- Provider or deployment availability not verified.
- Incomplete or broken, with a reproducible reason.

Separate code inspection, test results, live infrastructure checks, and end-to-end user tests. Do not claim that a feature works in production because its Python file, route, or SQL migration exists.
