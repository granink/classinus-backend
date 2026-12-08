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

## Files and storage

File flows use different modules depending on their source and destination, including uploads, libraries, R2 files, and external file relays. Verify read/write permissions and file ownership whenever adding a route or tool.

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

`api/profiles.py` (`supprimer_mon_compte`) first deletes the agents of the account, then `core/purge_compte.py` sends all the steps at once to the SQL function `purger_compte_atomique` (migration `2026_12_07_suppression_compte_atomique.sql`). That function deletes every row of the account and the Auth account in ONE transaction: if a step fails, nothing is deleted and the person can try again (error `PROFIL_FERMETURE_PARTIELLE`). Objects outside the database (R2 files, execution sandboxes, videos, images) are handled before or after the transaction, and their errors are logged without blocking. Consequence: a table with an account column must be listed in the purge, in the right order, or cascade from `auth.users`, otherwise its foreign key makes the whole deletion fail. The test `TestPurgeCouvreLesTablesDeCompte` checks the migrations against the purge. The real database schema must also be checked, because a table can exist without a migration (7 December 2026: two tables found this way, now purged).

Kept on purpose: `journal_actions` (security). Its `user_id` becomes NULL, and the `compte.suppression_demandee` line keeps the e-mail address. The privacy policy says so.

Copyright complaints (`signalements_bibliotheque`): the complaint is kept, because it documents the decision taken. When the e-mail address of the person who filed it is the one of the deleted account, the SQL function replaces `plaignant_email`, `plaignant_nom` and `plaignant_organisation` (required columns, so replaced rather than emptied). The copyright policy says so.
