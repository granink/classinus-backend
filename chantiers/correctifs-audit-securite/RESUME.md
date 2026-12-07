# Security audit fixes of 7 December 2026

[English version] · [Français](RESUME.fr.md)

- **Status:** in progress. The code is written on the branch and the Supabase migration is applied. Remaining: set the encryption key on Railway, encrypt the existing rows, redeploy the box service, review by Bourama, merge.
- **Last updated:** 2026-12-07
- **Repositories and services involved:** classinus-backend, classinus-frontend, Supabase (staging and production), Vultr server (box service)
- **Branch(es):** `chantier/correctifs-audit-securite` in classinus-backend and in classinus-frontend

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
