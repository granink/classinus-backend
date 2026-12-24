# Scaling: decisions and limits

Audit of 2026-12-08. Each point says what is intended, why, and what would change to scale up.

## Single process (intended, guarded by a warning)

`Procfile` runs `uvicorn` without `--workers`, with one Railway replica. This matches the in-memory state kept by the API (below). Do not add workers or replicas until that state is moved. `core/garde_processus_unique.py` logs an `ECHELLE:` warning at startup when `WEB_CONCURRENCY`, `UVICORN_WORKERS`, `GUNICORN_WORKERS` or `RAILWAY_REPLICA_COUNT` is above 1.

## In-memory state (justified, to move before running several processes)

- Animation video render jobs and files (`core/rendu_animation_travaux.py`): move to shared storage (R2).
- Image search cache (`docs/RECHERCHE_IMAGE.md`): a per-process cache, harmless to lose.
- Rate limit counters (`core/limitation_debit.py`): set `RATE_LIMIT_STORAGE_URI` (Redis) before any second process.
- Connection status cache (`core/etat_connexions.py`), token cache (`AUTH_CACHE_JETON_SECONDES`, see DECISIONS_SECURITE) and model configuration caches.
- Detached chat turns: finished turns are stored in the database (`CONSERVATION_TOURS_PERSISTES`) but the running stream lives in the process. Check before adding a replica.

## Supabase connections (one per module, intended)

Each module builds its own client with `core/client_http_supabase.py` (HTTP/1.1, 10 idle connections, 20 s expiry). They are deliberately not shared: the `ConnectionTerminated` fix was validated this way.

## Migrations

No tracking table: application is checked by hand per environment. The real order (two name formats) comes from `python scripts/ordre_migrations.py`. See `migrations/LISEZ_MOI.md`.

Since 2026-12-22: every new foreign key gets its index (the migration `2026_12_22_performance_index_et_politiques.sql` created all the missing ones), and RLS policies write `(select auth.uid())`, never a bare `auth.uid()`. A test (`tests/test_migrations_rls.py`) checks the second rule for migrations from that date.
 Backup tables (copies made before a data recovery) keep a primary key and no rights for `anon` or `authenticated` (`2026_12_22b_sauvegardes_cle_primaire_et_droits.sql`).

## Reproducible builds

`requirements.txt` keeps loose versions. `constraints.txt` pins the versions resolved on 2026-12-08 and is used by the Dockerfiles (Coolify, Render staging). Railpack (Railway production) reads `requirements.txt` only: pinning production too means replacing `requirements.txt` with the content of `constraints.txt`, a decision to make. Regenerate with `scripts/regenerer_constraints.sh`.

## Heavy image and root-level tests

The image carries ffmpeg, Chromium, LibreOffice and Node for video rendering, OCR and Office conversion. Renders run in isolated processes behind a queue (`TRAVAUX_SIMULTANES`). A dedicated service is the next step under load. `test_*.py` files stay at the root because CI calls them by name; `.dockerignore` keeps them out of Docker images.

## Not handled here

Splitting very large files (`core/registre_outils.py`, `core/serveur_mcp_espace.py`): without running the whole application it would be an avoidable risk. Do it file by file with the tests.
