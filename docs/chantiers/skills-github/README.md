# Skills found on GitHub (backend)

**English version** · [Version française](README.fr.md)

Worksite of 6 December 2026, requested by Bourama: Classinus can look for skills that people publish on GitHub, and for the public skills of Classinus itself, show them in the conversation, and let the person open a preview and click Add by themselves.

## The rules

- **Classinus never searches alone.** It searches only when the person asks, or after the person accepts its proposal ("Do you want me to look for a skill for this?"). The rule is written in the description of the tool `gerer_comportement_public` and in the `skills` display block.
- **Classinus never adds a skill.** The AI tool can only search and read (`chercher_github`, `explorer_github`, `consulter_github`). Adding is a separate route that only the Add button calls, after the preview. A test checks that the tool never calls the add function.
- **Nothing is executed.** A skill is a folder of text files. Only text files are copied. Files that are not text or are too large are left out, and the answer lists them.
- **Scripts are announced.** The preview lists the files that look like scripts (`.py`, `.sh`, `.js`, a `scripts/` folder), so the person decides knowing it.

## Routes

All need an account and are rate limited (`core/limitation_debit.py`).

| Route | What it does |
| --- | --- |
| `GET /api/skills-github?q=` | Skills of GitHub matching the words |
| `GET /api/skills-github/apercu?depot=&dossier=` | `SKILL.md`, file list, scripts found |
| `POST /api/skills-github/ajouter` | Copies the skill into the person's skills (normal creation, same limits as the editor) |

`depot` is `owner/name`; `dossier` is the folder of the skill in the repository (empty when `SKILL.md` is at the root). Both are checked before any call (`verifier_reference`).

## How the search works

GitHub refuses code search without a token. With the read only token `GITHUB_TOKEN_RECHERCHE` (optional environment variable, never the token used to push) the search looks for `SKILL.md` files. Without it, it searches repositories, then finds their `SKILL.md` files in the repository tree. Archived repositories and unreadable `SKILL.md` files are dropped, at most 3 skills per repository are kept, skills with a description come first, then the most starred. Results are kept 10 minutes in memory to spare the GitHub rate limit. Settings (`core/config_skills.py`): `SKILLS_GITHUB_RECHERCHE_RESULTATS`, `SKILLS_GITHUB_DELAI_SECONDES`, `SKILLS_GITHUB_CACHE_SECONDES`.

## Code map

- `core/skills_github.py`: all the logic.
- `api/skills_github.py`: routes, registered in `api/main.py`.
- `core/outils_comportements_publics.py`: actions `chercher_github`, `explorer_github` and `consulter_github` of the AI tool. `explorer_github` and `consulter_github` accept a repository found elsewhere (web search, link given by the person, including `github.com/.../tree/branch/folder` addresses): the skill folder is found through the GitHub API (`lire_reference` and `explorer_depot` in `core/skills_github.py`), never by cloning the repository. The code-workspace prompts and tool description (`core/construction_system_prompt.py`, `core/profils_agents.py`, `core/outils_execution_code.py`) say so explicitly, right next to the instruction to clone other public repositories.
- `core/profils_agents.py`: the `skills` block in `INSTRUCTIONS_FORMATS_AFFICHAGE` (field names shared with `lib/affichagesRiches.ts` in the frontend).
- `core/erreurs.py`: `SKILLS_GITHUB_INDISPONIBLE`, `SKILLS_GITHUB_LIMITE`, `SKILL_GITHUB_INTROUVABLE`, `SKILL_GITHUB_REFERENCE_INVALIDE`, `SKILL_GITHUB_ILLISIBLE` (French and English).
- Tests: `tests/test_skills_github.py`, `tests/test_affichages_riches_prompt.py`.

## Account deletion and export

No new table and no new column. A skill added from GitHub becomes a normal row of `skills` with its files, already covered by `core/purge_compte.py` and by the export.

## Status

Written and tested locally on the branch `feat/skills-github`. Not tried on a real server yet. To get the code search, add `GITHUB_TOKEN_RECHERCHE` (a read only token) on the server (Coolify). The migration `migrations/2026_12_07_skills_origine_github.sql` adds the column that prevents duplicates: adding the same skill again returns the existing copy.
