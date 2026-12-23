# Passage à l'échelle : décisions et limites

Audit du 08/12/2026. Chaque point dit ce qui est voulu, pourquoi, et ce qu'il faudrait changer pour monter en charge.

## Un seul processus (voulu, gardé par une alerte)

`Procfile` lance `uvicorn` sans `--workers`, avec une seule réplique sur Railway. C'est cohérent avec l'état gardé en mémoire (voir ci-dessous). Ne pas ajouter de workers ni de répliques tant que cet état n'est pas déplacé. `core/garde_processus_unique.py` écrit une alerte `ECHELLE:` dans les journaux au démarrage si `WEB_CONCURRENCY`, `UVICORN_WORKERS`, `GUNICORN_WORKERS` ou `RAILWAY_REPLICA_COUNT` dépasse 1.

## État gardé en mémoire (justifié, à déplacer pour passer à plusieurs processus)

- Suivi et fichiers des rendus vidéo d'animations (`core/rendu_animation_travaux.py`) : à déplacer vers un stockage partagé (R2).
- Cache de la recherche d'images (`docs/RECHERCHE_IMAGE.md`) : perte au redémarrage sans conséquence, mais un cache par processus.
- Compteurs de limitation de débit (`core/limitation_debit.py`) : définir `RATE_LIMIT_STORAGE_URI` (Redis) avant tout second processus.
- Cache de l'état des connexions (`core/etat_connexions.py`), cache du jeton (`AUTH_CACHE_JETON_SECONDES`, voir DECISIONS_SECURITE) et caches de configuration des modèles.
- Tours de chat détachés : les tours terminés sont conservés en base (`CONSERVATION_TOURS_PERSISTES`), mais le flux en cours vit dans le processus. À vérifier avant toute réplique supplémentaire.

## Connexions Supabase (une par module, voulu)

Chaque module crée son propre client via `core/client_http_supabase.py` (HTTP/1.1, 10 connexions en veille, expiration 20 s). Les connexions ne sont pas partagées volontairement : le correctif contre `ConnectionTerminated` a été validé ainsi. Le nombre de modules évolue, le commentaire du fichier ne donne plus de chiffre.

## Migrations

Pas de table de suivi : l'application est vérifiée à la main par environnement. L'ordre réel (deux formats de nom) est donné par `python scripts/ordre_migrations.py`. Voir `migrations/LISEZ_MOI.md`.

Depuis le 22/12/2026 : toute nouvelle clé étrangère reçoit son index (la migration `2026_12_22_performance_index_et_politiques.sql` a créé tous ceux qui manquaient), et les politiques RLS écrivent `(select auth.uid())`, jamais `auth.uid()` nu. Un test (`tests/test_migrations_rls.py`) vérifie la seconde règle pour les migrations à partir de cette date.
 Les tables de sauvegarde (copies faites avant une reprise de données) gardent une clé primaire et aucun droit pour `anon` ou `authenticated` (`2026_12_22b_sauvegardes_cle_primaire_et_droits.sql`).

## Builds reproductibles

`requirements.txt` garde des versions libres. `constraints.txt` fige les versions résolues le 08/12/2026 et est utilisé par les Dockerfile (Coolify, Render staging). Railpack (production Railway) lit `requirements.txt` seul : pour figer la production aussi, remplacer le contenu de `requirements.txt` par celui de `constraints.txt`, décision à prendre. Régénérer avec `scripts/regenerer_constraints.sh`.

## Image lourde et tests à la racine

L'image embarque ffmpeg, Chromium, LibreOffice et Node pour le rendu vidéo, l'OCR et la conversion Office. Les rendus tournent dans des processus isolés avec file d'attente (`TRAVAUX_SIMULTANES`). Séparer ces travaux dans un service dédié est la suite logique en cas de charge. Les fichiers `test_*.py` restent à la racine car la CI les appelle par nom ; `.dockerignore` les exclut des images Docker.

## Non traité ici

Découpage des très gros fichiers (`core/registre_outils.py`, `core/serveur_mcp_espace.py`) : sans exécution complète de l'application, un découpage serait un risque inutile. À faire fichier par fichier avec les tests.
