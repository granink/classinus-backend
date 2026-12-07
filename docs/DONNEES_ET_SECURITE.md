# Data and security

[English version] · [Français](DONNEES_ET_SECURITE.fr.md)

## Supabase

The backend uses Supabase for authentication, PostgreSQL, and associated storage. The core server variables are `SUPABASE_URL` and `SUPABASE_SECRET`.

`SUPABASE_SECRET` is a privileged credential. It must never be exposed to the browser, committed to the repository, or included in a mobile or desktop application.

The frontend uses a separate public anon key. A public key is not a replacement for authentication or database access policies.

## Authentication

Protected routes use backend authentication dependencies, especially those in `api/auth.py`. A user's identity must be derived from the validated token, not from an arbitrary ID supplied in the request body.

Public MCP servers have their own token verification and OAuth configuration, documented in [MCP and connectors](MCP_ET_CONNECTEURS.md).

## RLS and data isolation

Row Level Security (RLS) policies, constraints, and SQL functions are an integral part of data security. They are defined or modified by files in `migrations/`.

Before changing a table or function:

1. Read the existing migrations related to it.
2. Verify RLS policies, foreign keys, constraints, and RPC functions.
3. Add a versioned, repeatable migration whenever possible.
4. Test with an authorized user and with another user who must not have access.
5. Apply the migration to the relevant environment before deploying code that depends on it.

The use of a privileged server role is not a reason to remove application-level access controls.

## Secrets and configuration

AI provider, OAuth, push-notification, and storage secrets are configured in the backend runtime environment. The names and uses found in the repository are tracked in [`RAILWAY_DEPLOY.md`](./deployment/RAILWAY_DEPLOY.md).

Never commit real secrets, put a private key in a frontend `NEXT_PUBLIC_*` variable, return a stored integration token to the client, accept a client-provided `user_id` as proof of identity, or expose data belonging to another account.

## Stored OAuth tokens are encrypted

Added on 7 December 2026 after a repository audit. The columns `access_token`, `refresh_token`, `client_secret` and `bearer_token` (Notion, Google and other generic OAuth services, Higgsfield, platform MCP servers, custom MCP servers, Netlify, Render, Vercel) are encrypted by the application before they reach Supabase, with `core/chiffrement_jetons.py` (Fernet). A copy of the database, a backup or a SQL read is not enough to use them: the key lives only in the server environment.

- The key is the variable `JETONS_CLE_CHIFFREMENT`. Several keys separated by commas are accepted: the first one encrypts, all of them decrypt, which is how the key is changed without downtime.
- An encrypted value starts with `enc1:`. A value without that prefix is an old plaintext value: it is still read, and written back encrypted at the next write.
- Without the key nothing breaks, but values stay in plaintext and a warning is logged once. Setting the key on the server is therefore what turns the protection on.
- `scripts/chiffrer_jetons_existants.py` encrypts the rows that are already stored (`simuler`, then `appliquer`). It never prints a value.
- Every code path that writes one of these columns must call `chiffrer_jeton(...)`. `tests/test_chiffrement_jetons.py` fails the build if a write forgets it.
- Never store the key in the database, in the repository or in documentation.

## Row Level Security is guaranteed by the repository

Added on 7 December 2026. Production already had Row Level Security enabled on every table, but no migration said so. `migrations/2026_12_07_securite_rls_et_droits.sql` enables it on every table, removes the `anon` and `authenticated` rights from the token tables (only the backend reads them, with the service key), and creates the event trigger `classinus_rls_automatique`: every new table of the `public` schema receives Row Level Security when it is created. A table without a policy is closed to `anon` and `authenticated`; to open it, write the policy. `tests/test_migrations_rls.py` fails if a migration creates a table without enabling it.

The backend uses the service key, which bypasses Row Level Security: access control for user data lives in the code (the authenticated user is always the filter). Row Level Security is the second barrier for the public key used by the frontend, which only reads `articles_blog` directly.

## The box service does not see the Docker socket

Added on 7 December 2026. `boites_service/docker-compose.yml` no longer mounts `/var/run/docker.sock` in the box service. Only `socket-proxy` sees it, read only, and it lets through the calls the service needs (containers, exec, volumes, images). Swarm, secrets, image builds, plugins and system information are refused. The service reaches Docker through `DOCKER_HOST`. The service port listens on `127.0.0.1` by default (`BOITES_ECOUTE`): traffic from the Internet goes through the Coolify reverse proxy over HTTPS.

Known limit: the proxy filters the type of call, not its content. A compromised box service could still ask Docker to create a container with host access. To close that door completely, run Docker in rootless mode or with an isolated runtime (sysbox or gVisor).

## Files and storage

File flows use different modules depending on their source and destination, including uploads, libraries, R2 files, and external file relays. Verify read/write permissions and file ownership whenever adding a route or tool.
