# Security audit fixes of 7 December 2026

[English version] · [Français](RESUME.fr.md)

- **Status:** in progress. The code is written and the Supabase migration is applied. Remaining: set the encryption key on Railway, encrypt the existing rows, redeploy the box service, then the open points listed in the update of 9 December, review by Bourama, merge.
- **Last updated:** 2026-12-09
- **Repositories and services involved:** classinus-backend, classinus-frontend, Supabase (staging and production), Vultr server (box service)
- **Branch(es):** `chantier/correctifs-audit-securite-reprise` in classinus-backend and in classinus-frontend (the older `chantier/correctifs-audit-securite` branches are kept untouched)

## Goal in plain language
A repository audit, read like someone who does not know why the choices were made, listed risky architectures. Bourama asked to fix the first six, unless the repository contains a reason that justifies them.

## Verified work completed
Checked in the code and in Supabase:
1. **Plaintext OAuth tokens:** Fernet encryption of `access_token`, `refresh_token`, `client_secret`, `bearer_token` (`core/chiffrement_jetons.py`, wired into the nine connection modules). Tests in `tests/test_chiffrement_jetons.py`. Script `scripts/chiffrer_jetons_existants.py` for rows already stored.
2. **Row Level Security:** in production it was already enabled on every table (checked in the database on 7 December). The audit was wrong about the live state, but the repository did not guarantee it. Migration `2026_12_07_securite_rls_et_droits.sql` applied on staging and production: RLS everywhere, `anon` and `authenticated` rights removed from token tables, event trigger that enables RLS on every new table. Guard in `tests/test_migrations_rls.py`.
3. **Single service key:** not removed (the backend is the authorization layer). Compensated by point 2 and documented in `docs/DONNEES_ET_SECURITE.md`.
4. **Docker socket:** the box service goes through `socket-proxy` (filtered calls, read only socket), port listening on `127.0.0.1` by default, `no-new-privileges` and `cap_drop ALL`.
5. and 6. See the classinus-frontend repository (security headers, signed updates).

## Remaining work
1. Set `JETONS_CLE_CHIFFREMENT` on Railway (production and staging, two different keys), then run `python -m scripts.chiffrer_jetons_existants simuler` then `appliquer`. Until the key is set, tokens stay in plaintext.
2. Redeploy `boites_service` on the Vultr server with the new `docker-compose.yml`, then run `verifier_serveur.sh`. Not tried for real: there is no Docker server here. If the backend reaches the service by public address and port, set `BOITES_ECOUTE=0.0.0.0`.
3. To close the Docker door completely: rootless Docker or an isolated runtime (sysbox, gVisor).
4. Review with Bourama, merge into `main`, delete the branches and this folder.

## Decisions made by the project owner
- 7 December: fix the first six audit points, in a new branch, unless a justification is found in the repository.

## Open questions and uncertainty
- The encryption has not run against a real database with real connections: try it on staging after setting the key.
- The single service key (point 3) remains: removing it means rewriting data access with each person's token, a separate worksite.

## Instructions for the next reviewer or AI
First check the real repository and Supabase for the state of each point before continuing. Never write the encryption key in the repository or in documentation.

## Update of 9 December 2026
- **What this branch is:** the work as it stands, the code of `chantier/correctifs-audit-securite` replayed on top of the current `staging`, with this folder kept. No rebase of the old branch was done.
- **Already on staging:** the same code commit (`ed621cd`) was pushed to `staging` of classinus-backend before the decision to use a separate branch. The frontend part was NOT pushed to `staging`.
- **Added on top:** `scripts/chiffrer_jetons_existants.py` now skips a table that does not exist in the database (the staging database has no `vercel_mcp_tokens` table) instead of stopping.
- **Checked on 9 December:** the 152 public tables of the staging database all have RLS enabled, and the event trigger `classinus_rls_automatique` exists. The production database was last checked on 7 December and was not read again.
- **Tests:** `tests/test_chiffrement_jetons.py` (8) and `tests/test_migrations_rls.py` (2) pass. `test_higgsfield_routeur.py` has one failing test, identical before and after this work, unrelated to the audit.

### Audit points 7 and later, state read in the staging code
The branches `fix/audit-securite-points-7-13` and `fix/audit-confidentialite` contain nothing that is not already in `staging`, so their work is in. The WebSocket docstrings now agree (the token arrives in the first message, never in the URL). Still open or to verify:
1. CORS: `allow_credentials=True` with an origin pattern (`MOTIF_ORIGINES_CLOVIS`) in `api/main.py`. Check that nobody else can create a project whose address matches it.
2. JWT: `api/auth.py` has a per request cache (`_utilisateur_deja_verifie`). Check whether a verified token also avoids a Supabase Auth round trip on the next requests.
3. Single process: `Procfile` runs `uvicorn` without `--workers`. Check the in memory state (caches, running tasks) before adding workers.
4. 46 `create_client` calls in the backend, so 46 separate connection pools.
5. 32 lines of `requirements.txt` are not pinned to an exact version.
6. About 150 `test_*.py` files at the root of the backend, next to `tests/`.
7. One test still holds a fake service role token (signature `x`) that a secret scanner will flag.
8. `core/securite_url.py` resolves the name and checks the real IP. Check that the same IP is then used for the request (DNS rebinding window).
9. Migrations: two file name formats (`20261020_...` and `2026_08_02_...`), alphabetical order is not chronological, and no tracking tool.
10. Kept on purpose, to document and not to fix: the disabled folders `_desactive_programme/` and `_desactive_roles_hierarchie/` (safety markers, see CLAUDE.md).
