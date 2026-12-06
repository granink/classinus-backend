# Conversation sources: citation markers (backend)

[English version] · [Français](RESUME.fr.md)

- **Status:** the work note says the server-side changes have been in `main` since 5 December. Production behavior still awaits the project owner's verification.
- **Last note update:** 5 December 2026.
- **Repositories:** `granink/classinus-backend` (server instructions and numbering) and `granink/classinus-frontend` (rendering and display).

## What the backend does

The AI writes markers such as `[[n]]` after each passage that relies on source number `n`. The backend provides the system instruction and the numbered source context.

- Base instruction `<citations_sources>`: `REGLE_CITATIONS_SOURCES` in `core/profils_agents.py`, added to prompts by `core/construction_system_prompt.py` for clients other than Thonny.
- A note with source numbers is added to each sourced tool result in `_traiter_appels` in `core/execution_outils.py`.
- Conversation-wide numbering: a source already seen keeps its number; new sources continue after the highest number. The model receives `<sources_precedentes>` so it can cite sources from earlier messages. The original work note points to `docs/chantiers/SOURCES_CONVERSATION.fr.md`.
- The instruction was shortened on 5 December to define marker placement and source-handling rules.

## History

The instruction and note existed before 2 September and had previously been removed because the citation badges did not appear. The work note attributes the actual failure to the frontend renderer removing `citation:n` addresses, not to the AI instruction itself.

## Frontend dependency

The badge and panel are implemented in [the frontend work note](https://github.com/granink/classinus-frontend/blob/main/chantiers/sources-puces-citations/RESUME.md). The frontend rendering fix and the backend source-numbering instruction must both be present for the full user-visible flow.

## Remaining verification

The original note asks the project owner to verify the end-to-end result in production. The presence of the prompt instruction and source-numbering code does not prove that a live model consistently writes valid markers or that the frontend renders them correctly for every model.
