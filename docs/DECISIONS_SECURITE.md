> **English version** · [Version française](./DECISIONS_SECURITE.fr.md)

# Security decisions and related settings

This document answers an external audit dated 2026-12-07 (points 7 to 13). For each point: what was fixed, or why the choice is kept. A person or an AI reading the repository without knowing its history should find the justification here.

## 7. CORS

- Fixed. The Vercel origin pattern no longer accepts `classinus-evil.vercel.app`. It requires the Vercel team name at the end of the preview address (`core/origines_cors.py`). Setting: `CORS_EQUIPES_VERCEL` (default `petitbouras-projects`, comma separated list). Update it if the Vercel projects move to another team.
- Fixed. Methods and headers are an explicit list instead of `*`.
- Kept: `allow_credentials=True`. Authentication uses the `Authorization: Bearer` header, not a cookie, so a third party origin cannot replay the user's session.

## 8. Token verification by network call

- Kept by default, justified: each token is verified with Supabase Auth, with no memory between requests, so a suspended, deleted or signed out account is refused immediately. The check runs only once per HTTP request (`api/auth.py`, shared with the rate limiter).
- Added: a scaling lever, `AUTH_CACHE_JETON_SECONDES` (default 0, cap 60). With a positive value, a validated token is kept in memory (key: SHA-256 digest, never the token). Trade-off: a revoked account stays accepted until that delay. The code is in `core/verification_jeton.py`, used by every check (API, WebSockets, rate limiting).

## 9. WebSocket token

- Fixed: the documentation of `_verifier_token` (`api/canal_temps_reel.py`, `api/canal_agent_applicatif.py`) said the token is in the URL. It is in the first JSON message after the connection opens, field `auth_token`, never in the URL.

## 10. Messages between the page and iframes (frontend)

- Fixed in the frontend: the widget iframe now checks that the request comes from the parent window, and replies to the sender's origin when it is known.
- Kept, justified: the parent page listeners already check `event.source` (the origin of an iframe without `allow-same-origin` is opaque, so `event.origin` is not usable). The remaining `postMessage(..., '*')` calls are required: a page cannot target the opaque origin of an iframe, and the iframe does not know the page origin before the first message. These messages carry no secret and no personal data (palette, height, animation state).

## 11. Execution surface and DNS rebinding

- Fixed: `valider_url_externe` resolved the name, then the request resolved it a second time, and redirects followed by `requests` were not checked. The new `core/requests_externe_sur.py` module checks the IP address actually connected to, on every connection, including every redirect hop. It is used for every `requests` call whose address comes from a user.
- Known limit: the browser based site capture (`core/images_produits_publics.py`, Playwright) filters each request with `valider_url_externe` but the browser resolves the name itself. Address it if this feature opens to a wider audience.

## 12. Fake secrets in tests

- Fixed: test placeholder keys no longer look like JWTs (`cle-factice.pour-tests.sans-valeur`), so a scanner no longer reports them as real keys. The three segment shape is kept because the Supabase client checks it. A test (`tests/test_audit_securite_points_7_13.py`) prevents their return.
- Kept: the `anon` key in the frontend `next.config.mjs` is a public key by design (protected by RLS rules), not a secret.

## 13. Disabled code

- Kept, justified: `_desactive_programme/` and `_desactive_roles_hierarchie/` keep the old code by Bourama's decision (2026-08-29 and 2026-09-06), with warning files. Nothing in the application imports them.
- Fixed: these folders are excluded from the production image (`.dockerignore`), so no dormant surface is deployed.
