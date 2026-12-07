> [English version](./AI_AUDIT_GUIDE.md) · **Version française**

# Guide d'audit IA du backend Classinus

Ce guide aide une personne extérieure à examiner le backend sans traiter les routes enregistrées, les anciens modules, les migrations de base ou les notes de déploiement comme une preuve qu'une fonctionnalité est actuellement disponible.

## Fichiers à lire en premier

1. [Avis aux IA](AI_NOTICE.fr.md) et [ce qui est configuré dans Supabase et pas dans le code](SUPABASE_CONFIGURATION.fr.md) : à lire en premier, une partie du système n'est pas dans le code source.
2. [README du backend](../README.fr.md) : rôle du service, points d'entrée de l'architecture et variables de configuration.
3. [Inventaire de disponibilité des fonctionnalités](status/FEATURES_STATUS.fr.md) : interrupteurs serveur et limites importantes d'exécution.
4. [Architecture du backend](ARCHITECTURE.fr.md) : API, services métier, données et frontières des fournisseurs.
5. [Guide de déploiement](DEPLOIEMENT.fr.md) : chemins de déploiement présents dans le dépôt et limites de leur vérification.
6. [Dépôt frontend](https://github.com/granink/classinus-frontend) et son [guide d'audit IA](https://github.com/granink/classinus-frontend/blob/main/docs/AI_AUDIT_GUIDE.fr.md) : ce que la personne peut voir et lancer depuis l'interface.

## Quelle source fait autorité ?

- Examiner la branche par défaut `main` pour connaître l'état du code principal.
- Ne pas déduire qu'un code trouvé uniquement dans `staging` ou une autre branche de fonctionnalité fait partie du produit principal.
- Considérer `chantiers/` comme un registre historique de travaux, pas comme une preuve d'implémentation ou de disponibilité en production.
- Considérer `docs/status/` comme historique, sauf si le document décrit explicitement une nouvelle vérification du code actuel.
- Considérer `docs/archive/` comme de l'historique du projet.
- Considérer les fichiers SQL de `migrations/` comme des instructions de migration, pas comme une preuve que la migration a été appliquée au projet Supabase réel.

## Suivre chaque fonctionnalité de bout en bout

Pour chaque capacité annoncée, examiner :

1. L'enregistrement de la route dans `api/main.py`.
2. Les dépendances d'authentification et d'interrupteur de fonctionnalité au niveau du routeur.
3. Le gestionnaire de route et l'implémentation métier qu'il appelle.
4. Les adaptateurs fournisseur, identifiants API, quotas, état OAuth et tâches de fond.
5. Les tables, règles d'accès, migrations Supabase requises et schéma réel.
6. Les tests automatisés et vérifier s'ils ont réellement réussi.
7. Le point d'entrée frontend, si la capacité est destinée à l'utilisateur.

Une route enregistrée peut tout de même répondre que la fonctionnalité est indisponible. Un module métier peut exister sans être importé. Une migration peut exister sans avoir été appliquée. Un adaptateur fournisseur peut exister sans identifiant ni quota. Présenter ces situations séparément.

## Limites importantes des fonctionnalités

- **L'ancien code Programme est isolé.** L'ancienne implémentation classe/matière/chapitre se trouve dans `_desactive_programme/`. Ses fichiers d'avertissement interdisent sa réutilisation. Ne pas la confondre avec le système distinct de notions liées à un code dans `api/programme_notions.py`, `core/programme_notions.py`, `api/programme_catalogue_public.py` et `core/programme_catalogue_public.py`. Ces nouvelles routes sont enregistrées derrière l'interrupteur `bureau` et sont masquées par défaut.
- **Les interrupteurs portent sur des catégories.** `core/fonctions_desactivees.py` définit les interrupteurs serveur. Seuls `bureau`, `codes` et `modes_conversation` peuvent être rouverts pour une personne qui active le mode pédagogique personnel. Le serveur MCP public partagé retire les outils globalement masqués lors de son initialisation ; un réglage individuel ne rouvre pas ces outils sur le serveur partagé.
- **Le fournisseur d'exécution par défaut est E2B.** `core/boites_isolees.py` utilise `e2b` lorsque `EXECUTION_CODE_FOURNISSEUR` est absente ou invalide. Les boîtes Docker nécessitent `EXECUTION_CODE_FOURNISSEUR=docker`, `BOITES_URL` et `BOITES_TOKEN`. Le navigateur n'est disponible qu'en mode Docker et lorsque le service est joignable.
- **Les routes Higgsfield ne signifient pas que chaque aperçu est générable.** Le frontend n'expose la génération directe que pour les images Marketing Studio. Les routes backend dépendent aussi des identifiants fournisseur et des quotas.
- **Les notes de déploiement ne sont pas une infrastructure en direct.** Les fichiers et instructions Railway et Vultr/Coolify coexistent dans ce dépôt. Vérifier le tableau de bord réel du service, le commit déployé et son environnement avant d'affirmer quel fournisseur sert actuellement la production.

## Comment présenter les constats

Pour chaque capacité, indiquer un statut et joindre la preuve exacte dans le code :

- Implémentée dans le code et accessible par une route enregistrée.
- Route enregistrée, mais masquée ou refusée par un interrupteur de fonctionnalité.
- Disponible uniquement lorsque des variables d'environnement ou conditions externes précises sont réunies.
- Code historique ou isolé qui ne doit pas être réutilisé.
- Migration présente, mais application à la base réelle non vérifiée.
- Disponibilité du fournisseur ou du déploiement non vérifiée.
- Incomplète ou défectueuse, avec une raison reproductible.

Séparer la lecture du code, les résultats de tests, les vérifications d'infrastructure réelle et les tests complets du point de vue utilisateur. Ne pas affirmer qu'une fonctionnalité fonctionne en production simplement parce que son fichier Python, sa route ou sa migration SQL existe.
