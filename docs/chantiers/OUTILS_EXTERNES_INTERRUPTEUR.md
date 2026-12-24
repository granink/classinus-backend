# External exposure switch for tools

**English version** · [Version française](OUTILS_EXTERNES_INTERRUPTEUR.fr.md)

Added on 2 December 2026 at Bourama's request. A tool is written **once**, for Classinus. To let an external client (for example Claude, through the `/mcp/espace` MCP server) use it, you only flip its switch to "exposed". Nothing is rewritten, neither for existing tools nor for new ones.

## How it works

- The internal server `mcp_generation` remains the only source of tools.
- At startup, `core/exposition_externe.py` analyses every internal tool and decides whether it **can** be exposed.
- For each exposed tool, a thin wrapper is registered on the external server `mcp_espace`, named `clovis_<name>`, with the same schema, description and code.
- The only difference between the two servers is how they know **who** is calling. Internally, identity comes from the local request. Externally, it comes **only from the already verified token**. The wrapper gives the tool a context where `user_id` is the token's and `agent_id` is `clovis`. Nothing the caller sends can change that.
- The switch works live: the server rereads the table at most every 30 seconds, without a redeploy.

## Everything is closed by default

- No row in the `outils_exposition_externe` table = tool closed. A new tool therefore stays closed until you open it.
- If the table is unreadable (outage, table not created yet), nothing is exposed and the error is logged.
- Tools written by hand in `core/serveur_mcp_espace.py` are never touched. If a `clovis_<name>` already exists there, it keeps priority (reason `NOM_DEJA_PRIS`).

## What cannot be opened

| Reason | Meaning |
| --- | --- |
| `CHAT_SEULEMENT` | Decision already made: timers, student memory, mode change. |
| `APPAREIL_A_DECIDER` | Live channel tools (screen, app, PC, phone). Closed until an explicit decision allows them. |
| `LIE_A_UNE_CONVERSATION` | The tool acts on the current conversation, which does not exist externally. Detected automatically. |
| `CONTEXTE_INCONNU` | The tool reads information the external server does not provide. Detected automatically. |
| `NOM_DEJA_PRIS` | A hand-written external tool already has this name. |
| `SOURCE_ILLISIBLE` | The code could not be analysed, closed for safety. |

## Opening or closing a tool

Routes reserved for administrators (`profiles.role = 'admin'`), the base of the future interface button:

- `GET /api/admin/outils-externes`: every internal tool, with `exposable`, `expose` and the reason for any block in French and English.
- `PUT /api/admin/outils-externes/{nom_outil}` with `{"expose": true}` or `{"expose": false}`. Opening a tool that cannot be exposed is refused (409). Closing is always allowed.

Without the API: `update public.outils_exposition_externe set expose = false;` closes everything at once.

## Adding a new tool

1. Write the tool on the internal server, as before (`@mcp_generation.tool()`).
2. That is all for the code. The tool is closed externally.
3. To open it: the button (or the `PUT` route) above. No deployment, no migration.

A tool that reads `conversation_id` or any context other than `user_id` and `agent_id` cannot be opened. This is intentional.

## Table `outils_exposition_externe`

Migration: `migrations/2026_12_02_outils_exposition_externe.sql`, to apply **after** the code is deployed. Row level security is on with no rules: only the backend reads and writes.

| Column | Purpose |
| --- | --- |
| `nom_outil` | Name of the internal tool. Primary key. |
| `expose` | The switch. |
| `modifie_par` | The administrator who flipped the switch. `ON DELETE SET NULL`. |
| `updated_at` | Last change. |

The table is kept apart from `registre_outils_plateforme` on purpose: inserting into the latter triggers a "new tool" notification to users. It holds no ordinary user data, so it needs no entry in account purge or in the data export. The only person identifier is an administrator's, which is cleared when that account is deleted.

## Annotations sent to external clients

- Tool in `OUTILS_SENSIBLES`: `destructive_hint = true`.
- Name starting with a read verb (`lire`, `consulter`, `chercher`, `rechercher`, `lister`) and not sensitive: `read_only_hint = true`.
- Everything else: `read_only_hint = false`, and **nothing is claimed** about being destructive, so the client assumes the worst. Some `gerer_*` tools can delete depending on the requested action.

## Tests

`tests/test_exposition_externe.py`: closed by default, database outage, live opening and closing, same schema as the internal tool, identity taken from the token and never from the caller, non exposable tools, priority of hand-written tools. No network.
