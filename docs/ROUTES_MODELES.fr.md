# La route de chaque modèle

[English](./ROUTES_MODELES.md) · [Version française]

Dans Supabase, on choisit par qui passe chaque modèle, sans toucher au code (`core/routes_llm.py`).

## Valeurs

- `directe` : la route d'origine, sans intermédiaire.
- `openrouter`, `vultr`, `baseten` : par ce fournisseur.
- `promptix`, ou toute ligne de `routes_llm` qui a une adresse compatible OpenAI.

## Réglages

Pour tous les modèles (réglage général) :

```sql
update public.routes_llm set par_defaut = false where par_defaut;
update public.routes_llm set par_defaut = true where cle = 'promptix';
```

Couper le réglage général : la première ligne seule.

Pour un modèle (passe avant le réglage général, vide pour le suivre) :

```sql
update public.modeles_llm set route = 'directe' where modele_id = '<id du sélecteur>';
```

## À savoir

- Une route sans clé sur le serveur, ou sans nom connu pour le modèle, est ignorée.
- Le nom utilisé est `modele_id_openrouter` (ou `modele_id_vultr`, `modele_id_baseten`). S'il diffère ailleurs : `noms_routes`, par exemple `{"promptix": "éditeur/modèle"}`.
- `openrouter` et les passerelles repartent sur la route d'origine si l'ouverture échoue. `vultr` et `baseten` forcés n'ont pas ce repli partout.
- Le routeur gratuit `openrouter/free` ignore le réglage général.
- Nouvelle passerelle : une ligne dans `routes_llm` (`cle`, `adresse`, `variable_cle`) et sa clé sur le serveur.
- Clé de Promptix : variable `PROMPTIX_API_KEY`.
- Le serveur relit les réglages environ chaque minute.
