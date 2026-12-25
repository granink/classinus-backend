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

Copies de sécurité des workspaces de code : une copie du dossier de travail est gardée hors du workspace (module `core/sauvegarde_workspace.py`, préfixe R2 `sauvegardes-workspace`, table `execution_code_sauvegardes`) pour que l'élève retrouve son travail si le workspace se ferme ou est recréé. Elle fait au plus 200 Mo (`backup_max_bytes`), est conservée 30 jours après la dernière activité (`backup_retention_days`), n'est jamais servie par la route publique `/fichiers/r2`, et disparaît à la fermeture du workspace, à l'expiration et à la suppression du compte.

## Dépôt public : ce qui est public, ce qui ne doit jamais être commité

Ce dépôt est public. Le schéma (`migrations/`), les noms de tables et de fonctions et la documentation technique sont publics volontairement : ils permettent à un contributeur ou à un auditeur de comprendre le système, et la sécurité des données repose sur les règles d'accès et sur le code, pas sur le secret de la structure. La décision de garder le dépôt public appartient au propriétaire du projet.

Ce qui ne doit jamais être commité, dans aucun fichier (code, tests, migrations, commentaires, documentation) :

- Une vraie adresse e-mail, un identifiant de compte, un numéro de téléphone ou le nom d'une personne. Utiliser une adresse inventée comme `adresse@exemple.com`.
- Un droit accordé à une personne (par exemple l'accès anticipé à un modèle pour une adresse). Ces lignes s'ajoutent à la main dans la table, jamais par une migration.
- Un vrai secret ou jeton. Les clés de test ne doivent pas ressembler à de vraies clés.

Le test `tests/test_audit_confidentialite.py` échoue si l'adresse ou l'identifiant de compte du propriétaire revient, ou si une migration insère une adresse e-mail. Date : 7 décembre 2026 (audit de confidentialité, points 14 à 16). L'historique du dépôt contient encore les valeurs retirées à cette date : le réécrire est une décision du propriétaire du projet.

## Où vont les données personnelles (fournisseurs d'IA)

Un message envoyé à Classinus part chez le fournisseur d'IA du modèle choisi (fournisseurs listés dans `core/fournisseurs_llm.py`, joints en direct ou par Vultr ou Baseten). C'est la raison d'être du produit, et la personne écrit ou approuve ce qui est envoyé.

Ce qu'un fournisseur reçoit :

- La conversation : les messages de la personne, les fichiers et les résultats d'outils qu'elle contient.
- Les consignes construites pour cette personne (`core/construction_system_prompt.py`) : son bloc de configuration (comportements et skills), le sommaire de ses fichiers de mémoire (`core/memoire_eleve.py`), ses dernières réponses aux QCM, les notions et signalements pertinents pour le message.

Ce qu'un fournisseur ne reçoit jamais :

- L'identifiant du compte ni l'adresse e-mail. Aucun adaptateur (`core/adaptateur_*.py`) ne les transmet, et le test `TestFournisseursSansIdentifiant` l'interdit. À noter : le masquage des arguments sensibles des outils (`core/masquage_arguments.py`) ne protège que ce qui est montré à la personne dans le chat. Les arguments d'origine restent inchangés pour le modèle, donc un secret écrit par la personne ou présent dans un résultat d'outil peut arriver chez le fournisseur.

Pourquoi le texte lui-même n'est pas pseudonymisé : la conversation et la mémoire sont ce que la personne veut que le modèle utilise. Remplacer les noms dedans casserait la fonction sans protéger la personne du fournisseur, qui lit de toute façon la conversation.

Points ouverts qui dépendent du propriétaire du projet, pas du code : les réglages chez les fournisseurs (pas d'entraînement sur les données, durée de conservation, accords de traitement des données).

## Âge minimum

Le dépôt ne vérifie pas l'âge à l'inscription : c'est un choix du propriétaire du 09/08 (la personne est traitée comme tout le monde tant qu'elle n'entre pas de code d'établissement, voir `core/restriction_mineur.py`). Depuis le 7 décembre 2026, un âge minimum de 15 ans est écrit dans la politique de confidentialité et dans les conditions d'utilisation (table `contenu_legal`, section « Âge minimum » de chaque texte, en français et en anglais). Pour le changer, modifier le chiffre dans ces deux sections dans Supabase. Valeur de départ choisie sur ordre du propriétaire : raisonnable et facile à modifier, en attendant sa décision.

## Suppression du compte

`api/profiles.py` (`supprimer_mon_compte`) supprime d'abord les agents du compte, puis `core/purge_compte.py` envoie toutes les étapes en une fois à la fonction SQL `purger_compte_atomique` (migration `2026_12_07_suppression_compte_atomique.sql`). Cette fonction supprime toutes les lignes du compte et le compte Auth dans UNE transaction : si une étape échoue, rien n'est supprimé et la personne peut réessayer (erreur `PROFIL_FERMETURE_PARTIELLE`). Les objets hors base (fichiers R2, boîtes d'exécution, vidéos, images, captures du chat déposées dans R2 sous `captures-chat/<compte>/` par `core/images_historique.py`) sont traités avant ou après la transaction, et leurs erreurs sont journalisées sans bloquer. Conséquence : une table portant une colonne de compte doit être listée dans la purge, dans le bon ordre, ou partir en cascade depuis `auth.users`, sinon la clé étrangère fait échouer toute la suppression. Le test `TestPurgeCouvreLesTablesDeCompte` compare les migrations à la purge. Le vrai schéma de la base doit aussi être vérifié, car une table peut exister sans migration (7 décembre 2026 : deux tables trouvées ainsi, désormais purgées).

Gardé volontairement : `journal_actions` (sécurité). Son `user_id` passe à NULL, et la ligne `compte.suppression_demandee` garde l'adresse e-mail. La politique de confidentialité le dit.

Plaintes de droit d'auteur (`signalements_bibliotheque`) : la plainte est conservée, car elle documente la décision prise. Quand l'adresse e-mail de la personne qui l'a déposée est celle du compte supprimé, la fonction SQL remplace `plaignant_email`, `plaignant_nom` et `plaignant_organisation` (colonnes obligatoires, donc remplacées et non vidées). La politique de droit d'auteur le dit.

## Photos du chat : adresses qui expirent

Les adresses sont stockées sans signature. Le serveur les signe à la sortie pour leur propriétaire (valables 24 à 48 heures) et `/fichiers/r2` refuse une adresse non signée. Interrupteur sans redéploiement : ligne `protection_photos_chat` de `parametres_outils` (1 en service, 0 éteint). Couvre seulement `images-publiques/chat/`. Code : `core/adresses_protegees.py`.

Les autres fichiers personnels (bibliothèque, documents créés, captures, aperçus) suivent le même principe, réglé par `protection_fichiers` (nombre d'heures, 0 pour éteindre) : une adresse sans signature valide n'ouvre qu'un fichier créé dans ce délai. La signature est ajoutée pour toute personne connectée, car un même fichier peut servir à plusieurs personnes : quelqu'un qui a un compte et qui détient déjà une adresse peut donc la renouveler.
