# Chantier: public products (backend)

Branch: `feat/produits-publics` (classinus-backend and classinus-frontend, same name). Requested by Bourama on 28/11/2026.
Full detail, decisions and remaining work: `chantiers/produits-publics/etat.md` in the classinus-frontend repository. Technical reference: [docs/chantiers/produits-publics/README.md](../../docs/chantiers/produits-publics/README.md).

## Decisions (do not reopen without asking him)

1. Any signed-in account publishes, live immediately, no validation first.
2. Images: uploaded by the creator AND captured automatically from the site (both).
3. Entry in the main menu of the app.
4. Report button on each product page, and removal by him (administrator): `POST /api/produits-publics/{id}/retirer-admin` or the report treatment.
5. Public product page rendered on the server so Google reads it.
6. Work on a test branch, not `main`; pushed as is on 28/11.

## Done (28/11/2026)

- Table `produits_publics` and column `signalements_bibliotheque.produit_public_id`, applied on the STAGING database only (project prchrczmcoqngesbzzfi).
- Logic, routes, image upload, automatic capture (desktop then phone, every request checked against internal addresses), report type, administrator removal, account purge, data export, limits in one config file.
- 18 tests passing (`test_produits_publics.py`), i18n tests passing, French and English error messages.
- The report insertion now skips empty fields: the staging table has no `type_emplacement` or `emplacement_id` column, so every report would have failed. To check on production too.
- 29/11/2026: tags suggested from existing ones, optional country, filters by several tags and by country (`GET /filtres`), column `pays` (migration `2026_11_29_produits_publics_pays.sql`, applied on staging and on production). 25 tests passing.

## To do

- Test the capture with the real browser on the Coolify server (never tested here: no Chromium in the working environment). Check the browser and its system libraries are in the image, and that the memory limit is enough for two captures at once.
- Check that the R2 image folder is publicly readable and that image addresses work from Google (the images are served by the backend `get_public_url` address).
- Test end to end on staging: publish, upload, capture, report, remove, delete the account (folder in R2 must disappear).
- Possible later: clicks on "Visit", stars, categories (not requested).
- Frontend remaining work: see the frontend `etat.md` (pages, form, English texts, sitemap, Discover pages, docs).

## 29/11/2026, étoiles
Type `produit` ajouté aux étoiles du catalogue public (`core/etoiles_catalogue_public.py`), champs `etoiles_count` et `mon_etoile` dans `ProduitPublic`, migration `2026_11_29_produits_publics_etoiles.sql` appliquée sur la production et sur staging. Une étoile par personne, pas de note. Détail côté écran : `chantiers/produits-publics/etat.md` du dépôt frontend.

## Fixes after the merge audit (30/11/2026, on `main`)

- Site capture: every redirect is now checked before it is followed (an internal address can no longer be reached through a redirect). Checked with a real browser.
- An address removed by an administrator cannot be republished by the same account (French and English message).
- Orphan images (attached to no product, older than 24 h) are deleted per account after each image is stored, at most once an hour. The 24 h and 1 h are a first choice, to confirm. Details in `docs/chantiers/produits-publics/README.md`.
- Fallback of the public server address now `https://api.classinus.com` instead of the old Railway domain. The Railway service "Classinus" has no domain and its last deployment failed on 14/10/2026; production runs on Render (`clovis-backend`).
- Not done: nothing else pending from the audit on the backend.

## 30/11/2026, community life, server side (requested by Bourama)
- Fully written: stars, comments with like and dislike, shares, sorting, comment reporting, `mon_etoile`, purge and export. Detail: [docs/chantiers/produits-publics/README.md](../../docs/chantiers/produits-publics/README.md).
- Taken into `main` on 30/11/2026 (frontend, backend, then production database), only the community work, not the rest of `staging`. The migration `migrations/2026_11_30_produits_publics_communaute.sql` is applied on staging and, as the last step, on production.
- Two stars on the same product existed (one on `main`, one on `travail-communaute`): Bourama decided to keep the one from the branch. The `main` product star (`EtoileProduit` on the frontend, `_mes_etoiles` variant on the backend) is gone.
- Choices to confirm: an account is enough to comment on a product and the creator name is always shown (follows "every profile is public"); the "public profile" setting is untouched.
- Verified: product tests (34 + 23), `test_i18n.py`, server start, same results before and after on the other test files, migration run twice plus scenarios (including account deletion) on a temporary local database.
