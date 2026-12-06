# Published sites: backend implementation notes

[English version] · [Français](RESUME.fr.md)

> Source snapshot: 6 December 2026. This note describes the implementation recorded in the work log. The original note states that the migration was applied in production; that claim was not independently verified against the live Supabase project during this cleanup. The listed tests were not run as part of this audit.

Original request: fix four problems with Classinus-published sites (the `publier_page` action):

1. Sites broke when changing sections or pages because only one page was served and `#section` links loaded Classinus inside the iframe.
2. A share link opened a Classinus page with its header, button, and footer instead of the site by itself.
3. Site updates did not change the shared link until the model manually republished.
4. The panel to the right of the conversation did not reload after an update.

## Implementation recorded on main

- `core/publication_page_workspace.py`: `assembler_site` embeds linked HTML pages (JSON tag `#dj-pages`, limit `PUBLICATION_PAGES_MAX`); includes `republier_conversation`.
- `core/partages_visuels.py`: public version number (`version`), `obtenir_version_publique`, share source metadata, and avoids rewriting when the generated code is unchanged.
- `core/outils_execution_code.py`: after `write_file`, `edit_file`, `run_code`, and `run_command`, automatically republishes sites shared from the conversation.
- `api/partages_visuels.py`: `GET /{id}/version` route.
- Migration: `migrations/2026_12_06_partages_sites_source.sql`. The original work note says it was applied to the production database on 6 December; this audit did not inspect the live schema to confirm that.
- Tests cited by the work note: `test_push_publication_workspace.py` and `test_partages_visuels.py`. Their presence does not mean they were run during this cleanup.

Frontend details: [granink/classinus-frontend, published sites](https://github.com/granink/classinus-frontend/blob/main/chantiers/sites-publies/RESUME.md).

## Verification boundary

This note describes the implementation recorded on `main`. It does not certify the current deployment, whether the migration is present in the live database, or whether automatic refresh works in production. Those points require separate live checks.
