# Rafraîchissement des jetons OAuth : un seul à la fois par connexion

[English version](RAFRAICHISSEMENT_JETONS.md) · [Français]

Constaté le 21/12/2026 dans les journaux de production. Plusieurs fournisseurs (Supabase MCP, Higgsfield, serveurs MCP personnels, Notion) font tourner le jeton de rafraîchissement : chaque rafraîchissement invalide le précédent. Quand deux requêtes de la même personne trouvaient le jeton d'accès expiré au même instant, les deux rafraîchissaient. La seconde utilisait un jeton déjà consommé et le fournisseur répondait « No such refresh token found ». La connexion semblait alors cassée pour la personne.

## Ce que fait le code

- `core/rafraichissement_jetons.py` donne un verrou par connexion (`verrou_connexion`).
- Sous le verrou, le code relit le jeton enregistré. Si une autre requête l'a déjà rafraîchi, le nouveau jeton est utilisé et le fournisseur n'est pas rappelé.
- Couverts : `connexions/platform_mcp_oauth.py`, `connexions/higgsfield_mcp.py`, `connexions/notion.py`, `connexions/mcp_personnalises_jeton.py`.
- `connexions/oauth_generique.py` (Google, GitHub) ne fait pas tourner son jeton de rafraîchissement et reste inchangé.

## Limite

Le verrou vit dans un seul processus. Le backend tourne aujourd'hui en un seul processus. S'il tourne un jour en plusieurs processus sur la même base, un verrou consultatif Postgres devra le remplacer.

## Garde

`tests/test_rafraichissement_jetons_concurrent.py` rejoue 8 appels simultanés par fournisseur (un seul appel au fournisseur attendu). Son contrôle statique échoue si un fichier de `connexions/` rafraîchit un jeton sans utiliser le verrou.
