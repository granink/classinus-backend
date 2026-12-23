# The route of each model

[English version] · [Français](./ROUTES_MODELES.fr.md)

In Supabase, choose what each model goes through, without touching the code (`core/routes_llm.py`).

## Values

- `directe`: the original route, with no intermediary.
- `openrouter`, `vultr`, `baseten`: through that provider.
- `promptix`, or any `routes_llm` row with an OpenAI-compatible address.

## Settings

For all models (general setting):

```sql
update public.routes_llm set par_defaut = false where par_defaut;
update public.routes_llm set par_defaut = true where cle = 'promptix';
```

To turn the general setting off, run the first line only.

For one model (wins over the general setting, empty to follow it):

```sql
update public.modeles_llm set route = 'directe' where modele_id = '<selector id>';
```

## Good to know

- A route with no key on the server, or no known name for the model, is ignored.
- The name used is `modele_id_openrouter` (or `modele_id_vultr`, `modele_id_baseten`). If it differs elsewhere, use `noms_routes`, for example `{"promptix": "vendor/model"}`.
- `openrouter` and gateways fall back to the original route when opening fails. A forced `vultr` or `baseten` does not have that fallback everywhere.
- The free router `openrouter/free` ignores the general setting.
- New gateway: one `routes_llm` row (`cle`, `adresse`, `variable_cle`) and its key on the server.
- Promptix key: `PROMPTIX_API_KEY` variable.
- The server rereads the settings about every minute.
