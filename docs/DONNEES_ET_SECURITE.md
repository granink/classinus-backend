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

Code workspace backups: a copy of the working folder is kept outside the workspace (module `core/sauvegarde_workspace.py`, R2 prefix `sauvegardes-workspace`, table `execution_code_sauvegardes`) so a student keeps their work if the workspace closes or is recreated. It is at most 200 MB (`backup_max_bytes`), kept 30 days after the last activity (`backup_retention_days`), never served by the public `/fichiers/r2` route, and removed when the workspace is closed, when it expires, and when the account is deleted.

## Public repository: what is public, what must never be committed

This repository is public. The schema (`migrations/`), table and function names, and the technical documentation are public on purpose: they let a contributor or an auditor understand the system, and the security of the data rests on the access rules and the code, not on hiding the structure. The decision to keep the repository public belongs to the project owner.

What must never be committed, in any file (code, tests, migrations, comments, documentation):

- A real e-mail address, account identifier, phone number or name of a person. Use an invented address such as `adresse@exemple.com`.
- A grant tied to a person (for example early access to a model for an address). Such rows are added by hand in the table, never inserted by a migration.
- A real secret or token. Test keys must not look like real keys.

The test `tests/test_audit_confidentialite.py` fails if the owner's address or account identifier comes back, or if a migration inserts an e-mail address. Dated 7 December 2026 (confidentiality audit, points 14 to 16). The history of the repository still contains values removed on that date: rewriting it is a decision for the project owner.

## Where personal data goes (AI providers)

A message to Classinus is sent to the AI provider of the chosen model (providers listed in `core/fournisseurs_llm.py`, reached directly or through Vultr or Baseten). This is the purpose of the product, and the person writes or approves what is sent.

What a provider receives:

- The conversation: the person's messages, the files and tool results they contain.
- The instructions built for this person (`core/construction_system_prompt.py`): their configuration block (behaviors and skills), the summary of their memory files (`core/memoire_eleve.py`), their recent quiz answers, the notions and reports relevant to the message.

What a provider never receives:

- The account identifier or the e-mail address. No adapter (`core/adaptateur_*.py`) passes them, and the test `TestFournisseursSansIdentifiant` forbids it. Note: the masking of sensitive tool arguments (`core/masquage_arguments.py`) only protects what is shown to the person in the chat. The original arguments stay unchanged for the model, so a secret typed by the person or found in a tool result can reach the provider.

Why the text itself is not pseudonymized: the conversation and the memory are what the person wants the model to use. Replacing names inside them would break the feature without protecting the person from the provider that reads the conversation anyway.

Open points that depend on the project owner, not on the code: the provider settings (no training on the data, retention, data processing agreements).

## Minimum age

The repository does not check age at sign-up: this is an owner decision of 9 August (a person is treated like everyone else until they enter an institution code, see `core/restriction_mineur.py`). Since 7 December 2026, a minimum age of 15 is written in the privacy policy and in the terms of use (table `contenu_legal`, section "Minimum age" of each text, in French and English). To change it, edit the number in those two sections in Supabase. Starting value chosen on the owner's order: reasonable and easy to change, until the owner decides.

## Account deletion

`api/profiles.py` (`supprimer_mon_compte`) first deletes the agents of the account, then `core/purge_compte.py` sends all the steps at once to the SQL function `purger_compte_atomique` (migration `2026_12_07_suppression_compte_atomique.sql`). That function deletes every row of the account and the Auth account in ONE transaction: if a step fails, nothing is deleted and the person can try again (error `PROFIL_FERMETURE_PARTIELLE`). Objects outside the database (R2 files, execution sandboxes, videos, images, chat screenshots stored under `captures-chat/<account>/` in R2 by `core/images_historique.py`) are handled before or after the transaction, and their errors are logged without blocking. Consequence: a table with an account column must be listed in the purge, in the right order, or cascade from `auth.users`, otherwise its foreign key makes the whole deletion fail. The test `TestPurgeCouvreLesTablesDeCompte` checks the migrations against the purge. The real database schema must also be checked, because a table can exist without a migration (7 December 2026: two tables found this way, now purged).

Kept on purpose: `journal_actions` (security). Its `user_id` becomes NULL, and the `compte.suppression_demandee` line keeps the e-mail address. The privacy policy says so.

Copyright complaints (`signalements_bibliotheque`): the complaint is kept, because it documents the decision taken. When the e-mail address of the person who filed it is the one of the deleted account, the SQL function replaces `plaignant_email`, `plaignant_nom` and `plaignant_organisation` (required columns, so replaced rather than emptied). The copyright policy says so.

## Chat photos: expiring links

Addresses are stored unsigned. The server signs them on the way out for their owner (valid 24 to 48 hours) and `/fichiers/r2` refuses an unsigned address. Switch without redeploying: row `protection_photos_chat` of `parametres_outils` (1 on, 0 off). Covers `images-publiques/chat/` only. Code: `core/adresses_protegees.py`.

Other personal files (library, created documents, captures, previews) follow the same principle, controlled by the `protection_fichiers` setting (number of hours, 0 turns it off): an address without a valid signature only opens a file created within that window. A signature is added for any signed-in person, because one stored file can belong to several people, so someone with an account who already holds an address can renew it.
