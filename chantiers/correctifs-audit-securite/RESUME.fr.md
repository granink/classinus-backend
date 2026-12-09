# Correctifs de l'audit de sécurité du 7 décembre 2026

[English version](RESUME.md) · Français

- **Statut** : en cours. Le code est écrit et la migration Supabase est appliquée. Reste : définir la clé de chiffrement sur Railway, chiffrer les lignes existantes, redéployer le service de boîtes, puis les points ouverts de la mise à jour du 9 décembre, validation de Bourama, fusion.
- **Dernière mise à jour** : 2026-12-09
- **Dépôts concernés** : classinus-backend, classinus-frontend, Supabase (staging et production), serveur Vultr (service de boîtes)
- **Branche(s)** : `chantier/correctifs-audit-securite-reprise` dans classinus-backend et dans classinus-frontend (les anciennes branches `chantier/correctifs-audit-securite` restent intactes)

## Le but, en langage clair
Un audit du dépôt, lu comme le ferait quelqu'un qui ne connaît pas les raisons des choix, a relevé des architectures risquées. Bourama a demandé de corriger les six premières, sauf si le dépôt contient une raison qui les justifie.

## Ce qui est déjà fait
Vérifié dans le code et dans Supabase :
1. **Jetons OAuth en clair** : chiffrement Fernet de `access_token`, `refresh_token`, `client_secret`, `bearer_token` (`core/chiffrement_jetons.py`, branché dans les neuf modules de connexions). Tests dans `tests/test_chiffrement_jetons.py`. Script `scripts/chiffrer_jetons_existants.py` pour les lignes déjà stockées.
2. **Row Level Security** : en production elle était déjà active sur toutes les tables (vérifié en base le 7 décembre), l'audit se trompait sur l'état réel mais le dépôt ne le garantissait pas. Migration `2026_12_07_securite_rls_et_droits.sql` appliquée sur staging et production : RLS partout, droits `anon` et `authenticated` retirés des tables de jetons, déclencheur qui active la RLS sur toute nouvelle table. Garde dans `tests/test_migrations_rls.py`.
3. **Clé service unique** : non supprimée (le backend est la couche d'autorisation). Compensée par le point 2 et documentée dans `docs/DONNEES_ET_SECURITE.md`.
4. **Socket Docker** : le service de boîtes passe par `socket-proxy` (appels filtrés, socket en lecture seule), port écoutant sur `127.0.0.1` par défaut, `no-new-privileges` et `cap_drop ALL`.
5. et 6. Voir le dépôt classinus-frontend (en-têtes de sécurité, signature des mises à jour).

## Ce qui reste à faire
1. Définir `JETONS_CLE_CHIFFREMENT` sur Railway (production et staging, deux clés différentes), puis lancer `python -m scripts.chiffrer_jetons_existants simuler` puis `appliquer`. Tant que la clé n'est pas définie, les jetons restent en clair.
2. Redéployer `boites_service` sur le serveur Vultr avec le nouveau `docker-compose.yml`, puis lancer `verifier_serveur.sh`. Non essayé en vrai : aucun serveur Docker ici. Si le backend joint le service par l'adresse publique et le port, définir `BOITES_ECOUTE=0.0.0.0`.
3. Pour fermer complètement la porte Docker : Docker en mode rootless ou runtime isolé (sysbox, gVisor).
4. Valider avec Bourama, fusionner dans `main`, supprimer les branches et ce dossier.

## Décisions prises par le propriétaire
- 7 décembre : corriger les six premiers points de l'audit, dans une nouvelle branche, sauf justification trouvée dans le dépôt.

## Questions ouvertes et incertitudes
- Le chiffrement n'a pas tourné contre une vraie base avec de vraies connexions : à essayer sur staging après avoir défini la clé.
- La clé service unique (point 3) reste : la supprimer demande de réécrire l'accès aux données avec le jeton de chaque personne, un chantier à part.

## Instructions pour le prochain relecteur ou la prochaine IA
Vérifier d'abord dans le dépôt réel et dans Supabase l'état de chaque point avant de continuer. Ne jamais écrire la clé de chiffrement dans le dépôt ni dans la documentation.

## Mise à jour du 9 décembre 2026
- **Ce qu'est cette branche :** le travail tel qu'il est, le code de `chantier/correctifs-audit-securite` rejoué sur le `staging` actuel, avec ce dossier conservé. L'ancienne branche n'a pas été rebasée.
- **Déjà sur staging :** le même commit de code (`ed621cd`) a été poussé sur `staging` de classinus-backend avant la décision d'utiliser une branche à part. La partie frontend n'a PAS été poussée sur `staging`.
- **Ajouté par-dessus :** `scripts/chiffrer_jetons_existants.py` ignore désormais une table absente de la base (la base de staging n'a pas de table `vercel_mcp_tokens`) au lieu de s'arrêter.
- **Vérifié le 9 décembre :** les 152 tables publiques de la base de staging ont toutes la RLS activée, et le déclencheur d'événement `classinus_rls_automatique` existe. La base de production a été vérifiée pour la dernière fois le 7 décembre et n'a pas été relue.
- **Tests :** `tests/test_chiffrement_jetons.py` (8) et `tests/test_migrations_rls.py` (2) passent. `test_higgsfield_routeur.py` a un test en échec, identique avant et après ce travail, sans lien avec l'audit.

### Points 7 et suivants de l'audit, état lu dans le code de staging
Les branches `fix/audit-securite-points-7-13` et `fix/audit-confidentialite` ne contiennent rien qui ne soit déjà dans `staging` : leur travail y est. Les docstrings du WebSocket sont maintenant cohérentes (le jeton arrive dans le premier message, jamais dans l'adresse). Encore ouvert ou à vérifier :
1. CORS : `allow_credentials=True` avec un motif d'origine (`MOTIF_ORIGINES_CLOVIS`) dans `api/main.py`. Vérifier que personne d'autre ne peut créer un projet dont l'adresse correspond.
2. JWT : `api/auth.py` a un cache par requête (`_utilisateur_deja_verifie`). Vérifier si un jeton déjà vérifié évite aussi un aller-retour vers Supabase Auth aux requêtes suivantes.
3. Un seul processus : le `Procfile` lance `uvicorn` sans `--workers`. Vérifier l'état en mémoire (caches, tâches en cours) avant d'ajouter des workers.
4. 46 appels à `create_client` dans le backend, donc 46 pools de connexions séparés.
5. 32 lignes de `requirements.txt` ne sont pas épinglées à une version exacte.
6. Environ 150 fichiers `test_*.py` à la racine du backend, à côté de `tests/`.
7. Un test contient encore un faux jeton service role (signature `x`) qu'un scanner de secrets signalera.
8. `core/securite_url.py` résout le nom et vérifie l'IP réelle. Vérifier que cette même IP est ensuite utilisée pour la requête (fenêtre de DNS rebinding).
9. Migrations : deux formats de nom de fichier (`20261020_...` et `2026_08_02_...`), l'ordre alphabétique n'est pas chronologique, et aucun outil de suivi.
10. Conservé volontairement, à documenter et non à corriger : les dossiers désactivés `_desactive_programme/` et `_desactive_roles_hierarchie/` (marqueurs de sécurité, voir CLAUDE.md).
