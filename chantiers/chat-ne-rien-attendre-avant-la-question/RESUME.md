# Le chat ne doit rien attendre avant d'envoyer la question

- **Statut** : en cours, travail directement sur main (décision de Bourama le 02/12). Groupes A (commit 6184ecd) et C livrés sur main le 02/12, pas encore vérifiés en staging ni mesurés en production. Temps par étape dans les journaux et retrait d'une lecture inutile du rattachement actif écrits le 02/12. Restent : appel d'échauffement (déjà commencé par le préchauffage de main), groupe B, notifications.
- **Dernière mise à jour** : 2026-12-02 (échauffement : palier, sommaire de la mémoire, skills et comportements de la personne en mémoire par personne, commun préchargé au démarrage, poussés sur main ; reste la mesure)
- **Dépôts concernés** : classinus-backend (chat, config des modèles), Supabase (surveillance des changements), Coolify/Vultr (serveur de production). Le frontend sera concerné par l'appel d'échauffement à l'ouverture de l'appli.
- **Branche(s)** : main. L'ancienne branche `chantiers/chat-attente` (partie de b54e957) ne sert plus : le dossier du chantier est sur main.
- **Code désactivé** : `codes` est masqué (`core/fonctions_desactivees.py`), donc le code actif et les comportements reçus par code ne sont plus lus. Seule la configuration de l'étudiant est utilisée. Ces éléments sont sortis du groupe B.
- **Choix des comportements pertinents (ex groupe D)** : désactivé, Bourama l'a précisé le 02/12. Il sort du chantier. Le groupe D ne garde que les notions pertinentes et la lecture des liens du message.
- **Palier de la personne** : il n'a rien à voir avec le message. Il appartient au groupe B (chargé à l'ouverture de l'appli, gardé en mémoire par identifiant d'utilisateur), pas au chemin de la question.
- **Deux sessions sur le même chantier** : le 02/12, une autre session a poussé le groupe A sur main pendant que celle-ci mesurait et nettoyait. Toujours faire `git fetch` sur main avant de reprendre.

## Le but, en langage clair
Bourama veut que la question de l'utilisateur parte au modèle tout de suite, sans rien attendre devant. Tout ce qui sert à préparer la réponse (profil, persona, outils, réglages, catalogues, textes) doit être prêt avant, chargé dès que l'utilisateur ouvre l'appli, et mis à jour seulement quand la donnée change. La règle est déjà dans `CLAUDE.md` (section "The chat answer never waits for anything it does not need") ; ce chantier la met en pratique sur la chaîne qui reste.

## Ce qui est déjà fait
Vérifié dans les journaux de production (Coolify, classinus-prod, api.classinus.com) et dans le code au commit b54e957 :
- Déjà en ligne : découverte MCP en parallèle, plus d'attente des MCP personnalisés, `outils_retenus` en arrière plan, question enregistrée en arrière plan, nom de l'agent en cache, autorisations permanentes lues en parallèle, configuration des modèles rafraîchie en arrière plan.
- Le serveur de production tourne bien le dernier code.

## Le constat (voir MESURES.md)
Une question prend environ 7 secondes de préparation avant de partir au modèle, puis environ 2,2 s côté modèle. Cause principale : le serveur est à Francfort, la base Supabase (production et staging) est à `us-west-1` (Californie). Chaque lecture coûte environ 0,2 s, et il y en a une quarantaine sur le chemin d'un message. Les correctifs précédents retiraient les lectures une par une ; le principe de départ, "au moment du message on va tout chercher", n'avait pas changé.

## Groupe A, fait le 02/12/2026
À l'expiration d'une valeur gardée en mémoire, le chat sert l'ancienne tout de suite et la nouvelle se recharge à côté (outil commun `core/cache_arriere_plan.py`). Appliqué à : la consigne de base Notion, les outils MCP de la plateforme (catalogues, serveurs et outils disponibles, réglages de budget), le réglage `distributeur_debloque` et la lecture `routeur_outils_auto` (nouveau `core/reglages_agent.py`), les skills officiels. Seul le tout premier chargement après un démarrage attend encore (sera traité par l'appel d'échauffement, section 3). Les relectures de secours restent en arrière plan en attendant les notifications Supabase (section 5).

## Groupe C, fait le 02/12/2026
Mode actif, mode pédagogique, mode source, guide actif, sections du guide et outils retenus sont gardés en mémoire du serveur, par conversation et par personne. Le clic (ou la fin du tour pour les outils retenus) met la valeur à jour tout de suite, donc le message suivant ne relit rien. À l'expiration du délai de secours, la valeur connue sert et la base est relue en arrière plan. Seul le premier message d'une conversation, après un démarrage du serveur, lit encore la base.

## Ce qui reste à faire
La liste à cocher détaillée est dans TACHES.md ; la liste des lectures est dans LISTE_LECTURES.md.

1. Faire la liste exacte de tout ce que le chat lit avant d'envoyer la question, et classer chaque élément : ne change jamais, change rarement, change à chaque message.
2. Ce qui change rarement : garder en mémoire du serveur, chargé à l'ouverture de l'appli (appel d'échauffement du frontend), mis à jour par les notifications Supabase (Realtime) et par les actions qui modifient la donnée. Données personnelles rangées strictement par identifiant d'utilisateur ; seuls les catalogues communs sont partagés.
3. Ce qui change à chaque message : le sortir du chemin de la question, en arrière plan.
4. Ajouter des temps par étape dans les journaux pour mesurer avant et après.
5. Tester sur staging, étape par étape, puis production.
6. Plus tard, décider de la région (voir Points ouverts).

## Décisions prises par Bourama
- 01/12/2026 : "rien, absolument rien, ne doit jamais faire attendre la réponse du LLM", tout se charge en arrière plan dès l'arrivée de l'utilisateur dans l'appli, ou en parallèle.
- 01/12/2026 : ce qui ne change presque jamais ne doit pas être relu à chaque message ni vérifié à intervalle régulier ; les actions qui le changent doivent prévenir. "Supabase peut prévenir, il doit le pouvoir" : on utilise les notifications de Supabase.
- Le serveur de production est à Francfort (confirmé par Bourama).

## Points ouverts
- Bourama n'a pas encore confirmé de lancer l'étape 1 (la liste de ce que le chat lit).
- Région : déplacer Supabase vers Francfort (projet à recréer, données, comptes, fichiers, clés serveur et Vercel) ou déplacer le serveur vers la côte ouest des États-Unis (plus simple, mais environ 100 ms de plus pour l'Europe et l'Afrique). Le plan ci-dessus rend cette décision moins urgente, elle n'est pas tranchée.
- Premier message juste après un déploiement : il part avec ce qui est prêt (compromis vitesse contre richesse, vitesse choisie par défaut d'après la règle). À faire confirmer.
- Limites du plan Supabase pour les notifications en direct (connexions, messages) à vérifier avant de s'y engager.

## Risques à surveiller (expliqués à Bourama le 01/12)
1. Servir les données d'un utilisateur à un autre (le plus grave) : tout le personnel rangé par identifiant, test dédié.
2. Montrer une ancienne version si une notification est manquée : rechargement complet en arrière plan au retour de la connexion, rechargement manuel possible.
3. Table oubliée dans la liste surveillée : une seule liste centrale, règle écrite dans le dépôt.
4. Premier message après déploiement moins riche : accepté, voir Points ouverts.
5. Mémoire du serveur qui grossit : ne garder que les utilisateurs actifs.
6. Régression sur le cœur du chat : staging d'abord, mesures avant et après, jamais en une fois.

## Pour l'IA qui reprend ce chantier
Avant d'agir : relire `CLAUDE.md` (section "The chat answer never waits..."), refaire `git log` pour voir si des correctifs sont arrivés depuis b54e957, et relire `api/chat.py` (`_resoudre_modele_force`, `_evenements_sse`) et `core/main.py` (`chat()`, vagues de contexte, `_construire_system_prompt`). Ne rien coder sans la confirmation de Bourama sur le plan. Expliquer en français simple, sans tirets dans les phrases, un seul sujet à la fois.
