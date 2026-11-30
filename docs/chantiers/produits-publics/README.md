# Public products (backend)

**English version** · [Version française](README.fr.md)

Chantier of 28 November 2026, requested by Bourama: a new "Products" section where any signed-in person publishes their product (a website, an app or a platform). Each product has a public page indexed by Google, with images, name, tagline, description, type, tags and a link.

## Decisions

- **Who publishes.** Any signed-in account, live immediately, no validation first.
- **Moderation.** Removal after a report (`signalements_bibliotheque`, type `produit_public`) or directly by an administrator (`POST /api/produits-publics/{id}/retirer-admin`). A removed product keeps its row (`statut = 'retire'`, reason, date) and disappears from every public route (404).
- **Images.** Uploaded by the creator and/or captured automatically from the site (desktop then phone). Stored in R2, bucket `images-publiques`, folder `produits/<account id>/`. Every image is re-encoded (JPEG, or PNG when transparent) and reduced to 1800 px wide; a logo is cropped to a 512 px square.
- **Author name.** Shown only when the author has a public profile, otherwise the page says nothing about who published it.

## Limits (all in `core/config_produits_publics.py`, overridable by environment variable)

20 published products per account, 8 images per product, 8 MB per uploaded image, 5 tags, 12 captures per hour per account, 2 captures at once on the server.

## Tags, countries and filters (29/11/2026)

- Tags: free text, 5 at most, lower-cased. The form suggests the tags already used by other people (`GET /filtres`), so the list grows by itself.
- Country: optional, up to 5 per product, chosen by the creator. Values come from the shared list of the public library (`bibliotheque_publique_pays`); a new country is added to it. Column `pays` (migration `2026_11_29_produits_publics_pays.sql`).
- The list screen has one "Filters" button holding the tags and the countries. Several tags narrow the list (all must match); several countries widen it (any of them).
- `GET /filtres` is kept in memory for 60 seconds (`PRODUITS_PUBLICS_FILTRES_CACHE_S`) and refreshed as soon as a product is published, edited, deleted or removed.

## Safety of the capture

The headless browser sends every request (page, redirects, scripts, images) through `valider_url_externe`: an address that points to the internal network is cut. Service workers and WebSockets are blocked and downloads are refused.

## Orphan images (30/11/2026)

An image that no product of the account uses (uploaded or captured, then abandoned, or for a product never published) used to stay stored until the account was deleted. `nettoyer_images_orphelines` (`core/images_produits_publics.py`) now runs after each image is stored: it deletes, in the account's own folder only, files that are attached to no product (removed products included) and are older than `IMAGES_ORPHELINES_DELAI_HEURES` (24 h). A recent image is always kept, so a form left open loses nothing. A given account is cleaned at most once per `IMAGES_ORPHELINES_INTERVALLE_S` (1 h), and a failure never blocks the upload. The 24 h and 1 h values are a first choice, to confirm.

## Public address of the server (30/11/2026)

The fallback of `URL_BASE_PUBLIQUE` (`core/mcp_auth_public.py`) pointed to the old Railway domain, which now answers "not found". It is now `https://api.classinus.com`. In production `URL_RESOURCE_SERVER_PUBLIC` still takes precedence.

## Routes

`GET /api/produits-publics` (search `q`, `type_produit`, repeatable `etiquettes` (the product must have all of them) and `pays` (at least one of them), paging `decalage` and `limite`), `GET /api/produits-publics/filtres` (tags and countries used by published products, with their count, plus the shared country list), `GET /api/produits-publics/{id}`, `GET /api/produits-publics/mes-produits`, `POST` (publish), `PUT /{id}`, `DELETE /{id}`, `POST /images` (multipart, `logo` flag), `POST /capture`. List and detail need no account.

## Clicks (29/11/2026)

Two counters per product: `ouvertures_count` (product page opened) and `visites_site_count` (click on "Visit", towards the creator's site). Route `POST /api/produits-publics/{id or address name}/clic` with `{"type": "ouverture"}` or `{"type": "site"}`, open without an account, rate limited per address (`PRODUITS_PUBLICS_CLICS_LIMITE`, 120 per minute by default). It returns `{ouvertures, visites_site}`. Every click counts, with no de-duplication per person (same rule as the public catalog). Adding 1 is done in the database by the function `incrementer_clic_produit_public` (migration `2026_11_29_produits_publics_clics.sql`, callable by the service role only), so two clicks at the same moment do not overwrite each other. Both totals are also in the returned product (`ouvertures`, `visites_site`). A removed or unknown product answers 404. Code: `compter_clic` in `core/produits_publics.py`, tests `TestClics`.

## Code map

- `core/produits_publics.py`: validation and all the logic.
- `core/images_produits_publics.py`: upload, capture, purge of a folder.
- `core/config_produits_publics.py`: every limit.
- `api/produits_publics.py`: routes. `api/signalements.py`: new report type.
- `migrations/2026_11_28_produits_publics.sql`: table `produits_publics` and column `produit_public_id` on the reports. `migrations/2026_11_29_produits_publics_pays.sql`: column `pays`.
- Tests: `test_produits_publics.py`.

## Account deletion and export

`produits_publics` is purged with the account (`core/purge_compte.py`, which also deletes the image folder in R2) and exported (`produits_publics` in `api/profiles.py`). The foreign key cascades to `auth.users`.

## Status

Table and `pays` column applied on the staging database and on the production database (29/11/2026).
