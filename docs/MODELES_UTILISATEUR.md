> **English version** · [Version française](./MODELES_UTILISATEUR.fr.md)

# My templates (user-provided Word, PowerPoint and Excel templates)

Work item of 21 December 2026. People provide their own templates so their documents follow their brand. This page describes what is in place (storage, routes, analysis). Wiring templates into the generators and the "My templates" screen (Perso section) are the next steps.

## Storage

- Table `public.modeles_utilisateur` (migration `migrations/2026_12_21_modeles_utilisateur.sql`): one row per template, with the format (`word`, `powerpoint`, `excel`), the name, `par_defaut`, `usage_auto` and the analysis as JSON (`analyse_fichier`).
- The file lives in R2, logical bucket `modeles-utilisateur`, under `<user_id>/<id><extension>`. The internal path is never returned by the API.
- One default template per person and per format (partial unique index). Removing the default also resets `usage_auto` to false. `usage_auto` starts as false: the template is only used when the person asks for it.
- The table is tied to the account: `ON DELETE CASCADE`, purged in `core/purge_compte.py` (the R2 file is deleted after the transaction) and included in the data export (`/me/export`).

## Routes (`api/modeles_utilisateur.py`)

All require a signed-in account and only reach the person's own templates. An identifier from another account returns a 404, like an unknown one.

| Route | Purpose |
|---|---|
| `GET /api/modeles?format=` | List, without the analysis |
| `GET /api/modeles/{id}` | Detail with the analysis |
| `POST /api/modeles` | Add (file, optional name) |
| `PATCH /api/modeles/{id}` | Name, `par_defaut`, `usage_auto` |
| `PUT /api/modeles/{id}/fichier` | Replace the file (same format) |
| `GET /api/modeles/{id}/fichier` | Download the original file |
| `DELETE /api/modeles/{id}` | Delete the row and the file |

Accepted formats: `.docx`, `.dotx`, `.pptx`, `.potx`, `.xlsx`, `.xltx`. There is no size cap, like the library. The protection is the archive check (unpacked size and compression ratio).

## Analysis (`core/analyse_modele.py`)

On add and on replace, the file is checked then analysed, without writing anything:

- Word: heading and text styles, theme fonts and colours, page (size, margins, orientation), header and footer (text, images, page number), distinct first page, logo, columns.
- PowerPoint: layouts and their areas, theme, number of masters, slide size. A template with no layout that has a title area is refused.
- Excel: sheets, header styles, number formats, frozen pane, auto filter, tables, charts, conditional formatting, dropdown lists, defined names.

Non blocking issues are returned as `{code, params}` warnings, translated by the screen. Blocking errors are API error codes (`MODELE_*`, see `core/erreurs.py` and the frontend `lib/erreurs.ts`, in French and English).

## Tests

`tests/test_analyse_modele.py` and `tests/test_api_modeles_utilisateur.py`.
