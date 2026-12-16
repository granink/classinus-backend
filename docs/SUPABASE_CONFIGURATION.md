# What is configured in Supabase and not in this code

[English version] · [Français](SUPABASE_CONFIGURATION.fr.md)

**Snapshot of the production database: 7 December 2026.** Read this before concluding that something does not exist, or that it works a certain way, from the source alone.

This is not an inventory of the database. It lists only the places where reading the code, without reading the live database, leads to a wrong conclusion. The numbers below are a dated snapshot: they change without any commit in this repository.

## 1. Which models exist and who can pick them

The model picker is built at runtime from tables, not from a list in the code.

- Tables: `modeles_llm`, `fournisseurs_llm`, `abonnements` (Free, Pro, Max, Ultra and the most powerful group each one opens), `textes_modeles_llm` (picker texts, French and English), `acces_anticipe_modeles`, `deblocages_modeles`. A model is ranked by its group (1 Elite to 5 Basic), see [model ranking by group](./chantiers/CLASSEMENT_MODELES_PAR_GROUPE.md).
- Capabilities of each model (since 14 December 2026): columns `voit_images`, `voit_videos`, `entend_audio`, `appelle_outils` and `capacites_verifiees_le` of `modeles_llm`, filled from `scripts/verifier_capacites_modele.py` before a model is added. `NULL` means not verified. See [Model capabilities](./CAPACITES_MODELES.md).
- Snapshot: 27 models from 9 providers (Anthropic, OpenAI, Google, xAI, Meta, DeepSeek, Z.ai, Alibaba, NVIDIA). Five providers (Anthropic, OpenAI, Google, xAI, Meta) carry the flag `reserve_abonnement` at provider level, and two models carry it individually (renamed from `bientot` on 7 December 2026, because the old name suggested "coming soon" while the flag means "reserved for subscribers"). A person without access sees these models greyed out with a lock, and a click opens the plans page (`/abonnements`). No text shown to people lives in the code: the lock tooltip (key `reserve_abonnement`), the badge (keys `badge_groupe_<n>`) and the names of the reasoning effort levels (keys `effort_<level>`) are all rows of `textes_modeles_llm`, in French and English, so they change in Supabase alone. If a row is missing, the text is simply empty. The word on a menu section (for example Articles) is a different thing and does mean a page that does not exist yet.
- Whether a person can select a given model depends on several things together: the provider flag, an early access list, manual unlocks, the person's plan, and a key present on the server. The code applies these rules (`core/fournisseurs_llm.py`), but the result for a given person cannot be derived from the code alone.
- `DISTRIBUTEURS_RESERVE_ABONNEMENT` in the code is only a fallback used when the database does not answer. It is not the live state.
- The database stores only the name of the environment variable that holds a provider key, never the key. Keys are server environment variables and are not in this repository.
- The migrations in `migrations/` are the history of changes, not the current catalogue.

## 2. Which tools are actually exposed

- Table: `registre_outils_plateforme`.
- A tool is offered only if its row is marked available. `core/mcp_tools.py` intersects what the code can do with this table.
- Snapshot: 133 tools registered, all marked available. A tool that exists in the code but has no available row is not offered.

## 3. Code execution limits

- Table: `execution_code_configuration` (a single row).
- It holds the daily and monthly minutes, command and download timeouts, output and file size limits, the monthly budget, the sandbox template and the allowed domains.
- The live values are in that row. Do not infer a limit from a constant you find in the code.

## 4. Access rules inside the database

- Snapshot of the public schema: 40 row level security policies, 39 SQL functions, 9 triggers, 1 view, and the `vector`, `pg_net` and `supabase_vault` extensions.
- Only 15 of the 200 migration files mention row level security, and 22 define functions. Migration files are instructions, not proof of what was applied.
- Do not conclude that access control is present or absent from this repository. It has to be checked against the live schema.
- No Supabase Edge Function is deployed. Server logic is the Python backend in this repository.

## 5. Visible content that is data, not code

Some texts and pages a person sees are rows, not files: blog articles (`articles_blog`), legal texts (`contenu_legal`), the picker texts mentioned above, the public library and the public notions catalogue. A text you cannot find in the code may live there.

## 6. Skills

- The official platform skills are in `skills_plateforme/` and are synchronized into the database by `scripts/synchroniser_skills_plateforme.py`. The folder in this repository is their source.
- Skills created by people belong to their account, exist only in the database and are not part of this repository.

## How to use this document

State what the code says, state that this part depends on the live database, and say plainly when you could not verify it. Statuses and evidence rules are in the [AI audit guide](AI_AUDIT_GUIDE.md).
