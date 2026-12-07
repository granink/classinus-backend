> [English version](./DONNEES_ET_SECURITE.md) · **Version française**

# Données et sécurité

## Supabase

Le backend utilise Supabase pour l’authentification, PostgreSQL et les stockages associés. Les variables serveur centrales sont `SUPABASE_URL` et `SUPABASE_SECRET`.

`SUPABASE_SECRET` est une valeur privilégiée : elle ne doit jamais être exposée au navigateur, enregistrée dans le dépôt ou incluse dans une application mobile/desktop.

Le frontend utilise une clé publique anon séparée. Une clé publique n’est pas un substitut à l’authentification ni aux règles d’accès en base.

## Authentification

Les routes protégées utilisent les dépendances d’authentification du backend, notamment `api/auth.py`. L’identité d’un utilisateur doit être déduite du jeton validé, pas d’un identifiant libre fourni dans le corps de la requête.

Les serveurs MCP publics ont leur propre vérification de jeton et leur configuration OAuth, décrites dans [MCP et connecteurs](MCP_ET_CONNECTEURS.md).

## RLS et séparation des données

Les politiques Row Level Security (RLS), les contraintes et les fonctions SQL font partie intégrante de la sécurité des données. Elles sont définies ou modifiées par les fichiers de `migrations/`.

Avant de modifier une table ou une fonction :

1. Lire les migrations existantes qui la concernent.
2. Vérifier les politiques RLS, les clés étrangères, les contraintes et les fonctions RPC.
3. Ajouter une migration versionnée et réexécutable lorsque c’est possible.
4. Tester avec un utilisateur autorisé et un autre utilisateur qui ne doit pas accéder aux données.
5. Appliquer la migration sur l’environnement correspondant avant le déploiement qui en dépend.

Le rôle serveur privilégié ne justifie pas de supprimer les contrôles d’accès applicatifs.

## Secrets et configuration

Les secrets de fournisseurs IA, OAuth, push et stockage sont configurés dans l’environnement d’exécution backend. Les noms et usages recensés sont maintenus dans [RAILWAY_DEPLOY.md](./deployment/RAILWAY_DEPLOY.md).

Ne jamais committer des secrets réels, envoyer une clé privée dans une variable frontend `NEXT_PUBLIC_*`, retourner un jeton d’intégration au client après l’avoir stocké, accepter un `user_id` client comme preuve d’identité ou exposer des données d’un autre compte.

## Les jetons OAuth stockés sont chiffrés

Ajouté le 7 décembre 2026 après un audit du dépôt. Les colonnes `access_token`, `refresh_token`, `client_secret` et `bearer_token` (Notion, Google et autres services OAuth génériques, Higgsfield, serveurs MCP de plateformes, serveurs MCP personnalisés, Netlify, Render, Vercel) sont chiffrées par l'application avant d'arriver dans Supabase, avec `core/chiffrement_jetons.py` (Fernet). Une copie de la base, une sauvegarde ou une lecture en SQL ne suffit pas à les utiliser : la clé vit uniquement dans l'environnement du serveur.

- La clé est la variable `JETONS_CLE_CHIFFREMENT`. Plusieurs clés séparées par des virgules sont acceptées : la première chiffre, toutes déchiffrent, c'est ainsi qu'on change de clé sans coupure.
- Une valeur chiffrée commence par `enc1:`. Une valeur sans ce préfixe est une ancienne valeur en clair : elle est toujours lue, et réécrite chiffrée à la prochaine écriture.
- Sans la clé, rien ne casse, mais les valeurs restent en clair et un avertissement est écrit une seule fois. Définir la clé sur le serveur est donc ce qui active la protection.
- `scripts/chiffrer_jetons_existants.py` chiffre les lignes déjà stockées (`simuler`, puis `appliquer`). Il n'affiche jamais une valeur.
- Tout code qui écrit une de ces colonnes doit appeler `chiffrer_jeton(...)`. `tests/test_chiffrement_jetons.py` fait échouer la construction si une écriture l'oublie.
- Ne jamais mettre la clé en base, dans le dépôt ni dans la documentation.

## La Row Level Security est garantie par le dépôt

Ajouté le 7 décembre 2026. La production avait déjà la Row Level Security active sur toutes les tables, mais aucune migration ne le disait. `migrations/2026_12_07_securite_rls_et_droits.sql` l'active sur toutes les tables, retire les droits `anon` et `authenticated` des tables de jetons (seul le backend les lit, avec la clé service), et crée le déclencheur `classinus_rls_automatique` : toute nouvelle table du schéma `public` reçoit la Row Level Security à sa création. Une table sans politique est fermée à `anon` et `authenticated` ; pour l'ouvrir, écrire la politique. `tests/test_migrations_rls.py` échoue si une migration crée une table sans l'activer.

Le backend utilise la clé service, qui contourne la Row Level Security : le contrôle d'accès aux données des utilisateurs vit dans le code (la personne connectée est toujours le filtre). La Row Level Security est la seconde barrière pour la clé publique utilisée par le frontend, qui ne lit directement que `articles_blog`.

## Le service de boîtes ne voit pas le socket Docker

Ajouté le 7 décembre 2026. `boites_service/docker-compose.yml` ne monte plus `/var/run/docker.sock` dans le service de boîtes. Seul `socket-proxy` le voit, en lecture seule, et il ne laisse passer que les appels nécessaires (conteneurs, exécution, volumes, images). Swarm, secrets, construction d'images, plugins et informations système sont refusés. Le service parle à Docker par `DOCKER_HOST`. Le port du service écoute sur `127.0.0.1` par défaut (`BOITES_ECOUTE`) : le trafic venant d'Internet passe par le proxy inverse de Coolify en HTTPS.

Limite connue : le proxy filtre le type d'appel, pas son contenu. Un service de boîtes compromis pourrait encore demander à Docker de créer un conteneur avec accès à l'hôte. Pour fermer complètement la porte, faire tourner Docker en mode rootless ou avec un runtime isolé (sysbox ou gVisor).

## Fichiers et stockage

Les flux de fichiers utilisent plusieurs modules selon leur origine et leur destination, notamment les uploads, les bibliothèques, les fichiers R2 et les relais de fichiers externes. Vérifier les permissions de lecture/écriture et le propriétaire du fichier à chaque ajout de route ou d’outil.
