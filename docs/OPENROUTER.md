# OpenRouter: one switch per provider

A single adapter (`core/adaptateur_openrouter.py`) and a single key (`OPENROUTER_API_KEY`) serve every model available on OpenRouter. Nothing is on by default.

## Two uses

1. **Send a provider through OpenRouter, with automatic fallback.** For a model already in the selector, set its OpenRouter id, then turn the provider on. If OpenRouter refuses (key, credit, quota, retired model), the call goes straight back to the original route with no error for the person, and OpenRouter is set aside for 10 minutes.
2. **Add a model served only by OpenRouter.** One row in `modeles_llm`, no code change. Effort levels come from the OpenRouter catalogue.

## Supabase settings

Columns added by `migrations/2026_12_11_openrouter.sql` (safe to replay):

- `fournisseurs_llm.openrouter_actif`: the provider switch (off by default).
- `modeles_llm.modele_id_openrouter`: the model id on OpenRouter.
- `modeles_llm.openrouter_seul`: the model exists only on OpenRouter.
- `modeles_llm.openrouter_fournisseur`: force a provider on OpenRouter (optional).

Turn a provider on:

```sql
UPDATE public.modeles_llm SET modele_id_openrouter = '<OpenRouter id>'
  WHERE modele_id = '<selector id>' AND modele_id_openrouter IS NULL;
UPDATE public.fournisseurs_llm SET openrouter_actif = true WHERE distributeur = '<provider>';
```

Turn it back off: `UPDATE public.fournisseurs_llm SET openrouter_actif = false WHERE distributeur = '<provider>';`

The server rereads this configuration about once a minute: no redeploy.

## Several keys

The keys on the server rotate (`core/rotation_cles_openrouter.py`): first the one named in Supabase, then `OPENROUTER_API_KEY`, `OPENROUTER_API_KEY_1`, `_2`, and so on. When OpenRouter refuses a key (free limit, credit used up, key cap, invalid key), the call goes again with the next one. OpenRouter counts the free limit per account: keys from one account share it.

## Free model

`openrouter/free` stays a separate case: Classinus picks the free chat model itself (see `core/modeles_gratuits_openrouter.py`).

## Providers served by Vultr, Baseten or DeepSeek's own route

The switch also works for models served only by Vultr or Baseten (Qwen, GLM, NVIDIA, Muse) and for DeepSeek, including with tools: OpenRouter goes first, and the call falls back to Vultr, Baseten or the direct route if OpenRouter refuses.
