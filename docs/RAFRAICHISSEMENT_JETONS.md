# OAuth token refresh: one refresh at a time per connection

[English version] · [Français](RAFRAICHISSEMENT_JETONS.fr.md)

Found on 2026-12-21 in production logs. Several providers (Supabase MCP, Higgsfield, personal MCP servers, Notion) rotate the refresh token: each refresh invalidates the previous one. When two requests of the same person found the access token expired at the same moment, both refreshed. The second one used a token already consumed and the provider answered "No such refresh token found". The connection then looked broken for the person.

## What the code does

- `core/rafraichissement_jetons.py` gives one lock per connection (`verrou_connexion`).
- Under the lock, the code reads the stored token again. If another request already refreshed it, the new token is used and the provider is not called a second time.
- Covered: `connexions/platform_mcp_oauth.py`, `connexions/higgsfield_mcp.py`, `connexions/notion.py`, `connexions/mcp_personnalises_jeton.py`.
- `connexions/oauth_generique.py` (Google, GitHub) does not rotate its refresh token and is left as is.

## Limit

The lock lives in one process. The backend runs as a single process today. If it ever runs several processes on the same database, a Postgres advisory lock must replace it.

## Guard

`tests/test_rafraichissement_jetons_concurrent.py` replays 8 simultaneous calls per provider (exactly one provider call expected). Its static check fails if a file of `connexions/` refreshes a token without using the lock.
