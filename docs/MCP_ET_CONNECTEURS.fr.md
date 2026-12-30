> [English version](./MCP_ET_CONNECTEURS.md) · **Version française**

# MCP et connecteurs

Classinus utilise MCP à deux niveaux : des serveurs internes consommés par ses propres moteurs, et des serveurs publics auxquels un client externe peut se connecter avec l’identité de l’utilisateur.

## Serveurs MCP exposés par l’API

Les montages sont configurés dans `api/main.py`. Les chemins actuels comprennent :

| Chemin | Fonction |
|---|---|
| `/mcp/generation` | outils de génération utilisés par l’application |
| `/mcp/execution-code` | exécution de code |
| `/mcp/video` | outils vidéo |
| `/mcp/github` | outils GitHub |
| `/mcp/netlify` | outils Netlify |
| `/mcp/public` | serveur MCP public lié aux ressources documentaires |
| `/mcp/espace` | serveur MCP public pour l’espace utilisateur |

Les chemins, transports et paramètres de sécurité doivent être vérifiés dans `api/main.py` et les modules `core/serveur_mcp_*.py`.

## Le connecteur Claude

Adresse : `https://mcp.classinus.com/mcp` (renvoyée en interne sur `/mcp/espace`, `core/aiguillage_hote_mcp.py`). Le serveur s'annonce sous le nom Classinus, avec son icône et des instructions qui demandent de lire le skill adapté avant d'agir (`core/identite_connecteur.py`).

- **Noms des outils** : les mêmes que dans Classinus, sans préfixe. Chaque outil a un titre lisible en français et en anglais.
- **Skills** : `gerer_skill` donne les skills personnels et, parmi les skills officiels, seulement ceux de `SKILLS_CONNECTEUR` (Word, Excel, PowerPoint, PDF, création de skills), sous un nom en français et en anglais, avec leurs fichiers. Les outils de documents rappellent quel skill lire. Ces skills officiels sont aussi déclarés en ressources MCP (`skill://classinus/...`).
- **Catalogue public** : les outils groupés `gerer_entree_catalogue_public`, `gerer_dossier_catalogue_public`, `gerer_comportement_public`, l'étoile et les commentaires.
- **Pas sur le connecteur** : la mémoire, la discussion avec Classinus, et `generer_document_long` (lié à une conversation et au modèle choisi dans Classinus).

## Documents depuis un client externe

Un client connecté à `/mcp/espace` peut créer un Word ou un PowerPoint et le modifier, avec les mêmes outils que Classinus. La recherche d’images, les PDF, les classeurs Excel, les fichiers LaTeX et le travail sur des PDF existants (fusionner, découper, tourner, remplir) sont ouverts de la même façon. Ces outils sont ouverts un par un par la table `outils_exposition_externe` (`core/exposition_externe.py`). L’outil `voir_rendu_document` (`core/outils_voir_rendu_espace.py`), toujours présent, lui montre en image une page ou une diapositive du fichier pour qu’il contrôle le résultat. Il ne passe ni par un espace d’exécution de code ni par un autre modèle.

## MCP publics et authentification

Les serveurs publics `/mcp/public` et `/mcp/espace` s’appuient sur le mécanisme OAuth de Supabase décrit dans `core/mcp_auth_public.py`. Le jeton présenté par le client externe est vérifié avant d’associer les appels à un compte.

La configuration publique utilise notamment `URL_RESOURCE_SERVER_PUBLIC` et l’URL de retour OAuth. Les réglages OAuth 2.1 / Dynamic Client Registration dans Supabase sont des prérequis opérationnels distincts du code. Vérifier [RAILWAY_DEPLOY.md](./deployment/RAILWAY_DEPLOY.md) et le tableau de bord Supabase avant d’activer une nouvelle instance.

## Les connecteurs vus depuis Claude

L’outil `demander_outils` de `/mcp/espace` montre les applications connectées par la personne dans Classinus (comptes et serveurs personnalisés), leurs outils et le réglage choisi dans Classinus (autorisé, demander, refusé). Le réglage est calculé avec la même fonction que la conversation dans Classinus. La règle est généraliste : tout serveur du registre qui n’est pas un outil interne de Classinus est un connecteur (`core/pont_connecteurs_claude.py::SERVEURS_INTERNES`). Cet outil ne fait que consulter. L’outil `utiliser_outil` exécute un outil seulement s’il est réglé sur « autorisé » : un outil refusé est rejeté avec l’indication de l’autoriser dans Classinus, et rien n’est exécuté si les réglages sont illisibles. L’outil `utiliser_outil_avec_accord` exécute les outils réglés sur « demander » : il est annoncé comme sensible, donc Claude demande l’accord de la personne avant l’appel, en montrant l’outil visé et ses paramètres. Un outil refusé ne s’exécute par aucun des deux.

La confirmation est affichée par Claude, pas par Classinus. Dans les réglages du connecteur sur Claude, `utiliser_outil` peut être mis sur « toujours autoriser » (Classinus n’exécute par lui que les outils autorisés), tandis que `utiliser_outil_avec_accord` doit rester sur « demander » : sinon le réglage « demander » de Classinus ne provoque plus aucune question.

**Lecture ou écriture.** Une seule règle vaut pour tous les connecteurs : un outil est une écriture tant qu'il n'est pas reconnu comme une lecture, d'après le premier mot de son nom (`core/registre_outils.py::est_outil_sensible_serveur_personnel`). La conversation, la page des permissions et le pont suivent la même règle, donc bloquer la catégorie « lecture » ou « écriture » porte exactement sur les mêmes outils partout. Les outils d'un serveur personnalisé demandent toujours par défaut. Chaque connecteur du registre doit avoir ses réglages de permissions (`core/permissions_outils.py`), ce que vérifie `tests/test_classement_connecteurs.py`.

## Connecteurs de comptes

Les routes de connexion sont organisées dans `connexions/` et `api/connexions*`. Les flux de démarrage, d’état et de finalisation OAuth sont gérés par le backend. Les jetons liés aux comptes doivent rester côté serveur et être séparés par utilisateur et fournisseur.

Les fournisseurs référencés dans le code et les migrations comprennent notamment Notion, GitHub, Higgsfield, Vercel, Railway et Supabase. Leur disponibilité dépend de la configuration OAuth et des migrations appliquées.

## Découverte des outils pour un message du chat

Avant qu’un message n’arrive au modèle, le backend construit le catalogue d’outils (`lister_outils_autorises_pour_agent` dans `core/mcp_tools.py`). Tous les serveurs actifs sont interrogés en même temps, et non l’un après l’autre : l’attente est celle du serveur le plus lent, et non plus la somme de tous. La lecture de la connexion de l’utilisateur à chaque service (une lecture en base chacune) fait partie de cette étape : avec douze services que l’utilisateur n’a pas connectés, elle coûtait environ 3 secondes avant le premier appel au modèle.

Le catalogue garde l’ordre du registre. Un serveur en échec, ou que l’utilisateur n’a pas connecté, est ignoré sans toucher aux autres. Le nombre de serveurs interrogés en même temps se règle par `MCP_DECOUVERTE_PARALLELISME` (16 par défaut). C’est l’application de la règle permanente de `CLAUDE.md` : la réponse du chat n’attend jamais ce dont elle n’a pas besoin.

Les serveurs MCP personnalisés ajoutés par l’utilisateur suivent la même règle. Un message ne les attend jamais : une liste déjà en mémoire sert tout de suite, même périmée, et sa mise à jour se fait en arrière-plan. Un serveur sans liste en mémoire est absent de ce seul message et disponible au suivant, dès que sa découverte est finie. `MCP_PERSO_ATTENTE_CHAT_SECONDES` (0 par défaut) règle combien de temps un message peut attendre. L’écran des outils garde une courte attente (`MCP_PERSO_ATTENTE_INTERFACE_SECONDES`) car il a besoin de la liste pour s’afficher.

Les serveurs MCP personnalisés gardent leur connexion ouverte d’un appel d’outil à l’autre. Un appel ouvrait une connexion neuve, refaisait la présentation avec le serveur (`initialize`), puis la refermait. Maintenant une connexion est gardée par personne et par serveur (`connexions/mcp_connexions_reutilisees.py`) et réutilisée jusqu’à une inactivité de `MCP_PERSO_CONNEXION_INACTIVITE_SECONDES` (300 par défaut), avec au plus `MCP_PERSO_CONNEXIONS_MAX` (200) connexions ouvertes en même temps, la plus ancienne inactive partant la première. Un serveur qui garde un état entre deux appels (navigateur ouvert, projet chargé) le garde désormais. Les connexions ne passent jamais d’une personne à l’autre. Le serveur est toujours relu avant chaque appel : un serveur retiré, désactivé ou déconnecté n’est jamais appelé, et toute modification faite par l’API ferme aussitôt ses connexions ; une adresse ou un jeton changés font de même à l’appel suivant. Un appel interrompu (bouton Arrêter, délai dépassé) ou en panne de connexion jette sa connexion, car l’état du serveur est inconnu : l’appel suivant repart d’une connexion neuve, comme avant. Le seul appel refait automatiquement est celui que le serveur refuse avec « Session terminated » sur une connexion réutilisée, avant d’avoir rien exécuté. Les connexions vivent sur leur propre boucle d’événements, dans un fil à part, car une session doit rester sur la boucle qui l’a ouverte. `MCP_PERSO_CONNEXIONS_REUTILISEES=0` revient à une connexion par appel.

La voie d’un message garde aussi un petit outil de tâches de fond, `core/taches_fond.py`. Les écritures qui ne décident pas de la réponse (pour l’instant, la liste des outils retenus d’une conversation, `outils_retenus_conversation`) y sont mises en file au lieu d’être attendues. Les écritures qui partagent une clé (ici la conversation) s’exécutent l’une après l’autre dans l’ordre où elles ont été lancées, donc une ancienne valeur n’arrive jamais après une plus récente. Une erreur dans une telle écriture va seulement dans les journaux. Il en va de même pour l’enregistrement de la question de la personne : `_enregistrer_question_en_fond` l’écrit en arrière-plan et rend un futur, et `_sauvegarder_echange` ne lit l’id de la ligne qu’à la fin du tour, quand la réponse est déjà partie (après 20 secondes sans id, la question est enregistrée avec la réponse, comme avant). Le nom affiché de l’agent (`_nom_agent`) suit la même règle : il est chargé pour tous les agents au démarrage du serveur, gardé en mémoire dix minutes et relu en arrière-plan ; un nom connu sert tout de suite, même périmé, et une relecture en échec ne l’efface jamais. Les permissions d’outils de la personne (table `permissions_outils` : autoriser, demander, bloquer) sont lues en arrière-plan dès le début du tour, en une seule lecture, et attendues seulement quand le modèle demande un outil (`AutorisationsDuTour`, qui sert toutes les méthodes de l’objet `Permissions`). Ce n’est pas un cache : c’est une barrière de sécurité, donc elle est relue à chaque tour et un réglage changé ou retiré ne sert jamais au tour suivant ; en cas de panne les réglages sont vides et les valeurs par défaut s’appliquent (la lecture passe, l’écriture redemande la confirmation). La vérification du catalogue des modèles Vultr (`resoudre_identifiant_vultr`) suit la même règle : la liste connue sert tout de suite, même après ses dix minutes, sa relecture part en arrière-plan (une seule à la fois) et elle est lue une fois au démarrage du serveur ; seule une première lecture sans liste connue attend le réseau. La liste des serveurs personnalisés d’une personne (table `mcp_personnalises`) est lue une fois par message au lieu de trois : la liste des outils, les catégories et les états partagent les mêmes lignes, gardées 30 secondes (`MCP_PERSO_CACHE_SERVEURS_SECONDES`) et relues en arrière-plan. Toute modification faite par l’API (ajout, réglage, activation, suppression) vide l’entrée aussitôt. L’exécution d’un outil relit toujours le serveur et refuse un serveur retiré ou désactivé : une liste un peu ancienne ne contourne rien. Les autorisations permanentes ne font pas partie de ce cache.

Préparation à l’arrivée : la première requête connectée d’une série (l’appli en envoie une douzaine à l’ouverture) lance en arrière-plan ce que le prochain message du chat lira (`core/prechauffage_arrivee.py`, branché dans `api/auth.py`) : les serveurs MCP personnalisés de la personne et leur découverte, et l’état de ses connexions. Elle ne retarde jamais la requête qui la déclenche, ne se lance jamais pour la requête du chat elle-même, ne touche jamais aux autorisations permanentes, et une personne n’est préparée qu’une fois toutes les 120 secondes (`PRECHAUFFAGE_DELAI_SECONDES`). L’état des connexions sert même s’il a jusqu’à 10 minutes et se relit en arrière-plan ; connecter ou déconnecter un service le vide aussitôt, et une relecture déjà en cours ne peut pas remettre l’ancien état.

Tests : `tests/test_decouverte_outils_parallele.py`, `tests/test_mcp_perso_sans_attente.py`.

## Délai d'un appel d'outil

Chaque appel d'outil MCP a un **délai d'inactivité** : 60 secondes par défaut (`DELAI_OUTIL_DEFAUT_SECONDES`), que le modèle peut allonger lui-même avec le paramètre facultatif `delai_max_secondes`, jusqu'à `DELAI_OUTIL_MAX_SECONDES` (600). Le code qui attend l'appel est `_appeler_avec_delai_et_arret` dans `core/mcp_tools.py`.

Un serveur qui envoie des notifications de progression MCP (`notifications/progress`, pour un appel qui porte un `progressToken`) remet le compteur à zéro à chacune : un outil long qui signale sa progression n'est donc plus coupé au bout de 60 secondes alors qu'il travaille encore. Le client donne un `progress_callback` à `call_tool` (`core/suivi_progression_outil.py`), pour les serveurs intégrés et pour les serveurs personnalisés, connexions réutilisées comprises. Un plafond total, `DELAI_OUTIL_TOTAL_MAX_SECONDES` (1800, jamais sous le délai propre de l'appel), borne quand même l'appel : un serveur qui envoie de la progression sans jamais finir ne peut pas le tenir indéfiniment. Un serveur qui n'envoie aucune progression garde le comportement d'avant : l'appel est coupé à la fin de son délai. Le bouton Arrêter reste prioritaire sur tout cela.

Tests : `tests/test_delai_outils_progression.py`.

L'appel vers l'exécution de code et le navigateur a son propre délai de transport (300 secondes par défaut, `CLASSINUS_EXECUTION_CODE_DELAI_APPEL_SECONDES`) : la boîte peut mettre 60 secondes à démarrer, puis la commande peut durer 180 secondes. Les autres durées des outils internes sont dans `docs/GENERATION_EXCEL_LATEX.fr.md`.

## Serveurs personnalisés : autoriser d’un coup les outils non sensibles

Tous les outils d’un serveur ajouté par l’utilisateur (préfixe `custommcp_`) demandent une confirmation, car un outil externe quelconque n’a pas de convention fiable de lecture seule. Depuis le 17 novembre 2026, la personne peut autoriser, une seule fois par serveur, tous ses outils **non sensibles**, au lieu de cliquer sur « Toujours autoriser » outil par outil (un serveur peut en exposer des dizaines).

- **Réglage.** Colonne `autoriser_non_sensibles` (booléen, `false` par défaut) de `mcp_personnalises` (migration `2026_11_17_mcp_perso_autoriser_non_sensibles.sql`). Il se règle à trois endroits : une case à l’ajout d’un serveur (`autoriser_non_sensibles` dans `POST /api/mcp-personnalises`), une case sur la carte de confirmation d’un outil non sensible (`toujours_autoriser_serveur` dans le corps de reprise du chat) et un interrupteur dans le panneau du serveur (`POST /api/mcp-personnalises/{id}/autorisation-non-sensibles`). Le serveur doit appartenir à la personne.
- **Ce qui est non sensible.** Le serveur déclare l’outil en lecture seule (`readOnlyHint: true`) ou, quand le serveur ne dit rien, le nom de l’outil commence par un verbe de lecture (`get`, `list`, `search`, `fetch`, `read`, `describe`, `find`, `show`, `view`, `lookup`, `count`, et leurs équivalents français). `query` et `check` n’y sont pas. Un serveur qui déclare `readOnlyHint: false` l’emporte toujours sur le nom. Un outil inconnu du processus en cours est traité comme sensible. La décision est prise à la découverte (`_est_non_sensible` dans `connexions/mcp_personnalises.py`).
- **Effet.** `charger_autorisations` ajoute un repère par serveur actif autorisé (`custommcp_auto:<6 caractères de l’identifiant du serveur>`, jamais enregistré dans `autorisations_outils_permanentes`). `_est_outil_sensible` saute la confirmation seulement pour un outil non sensible d’un tel serveur. Les outils sensibles gardent le bouton « Toujours autoriser » outil par outil.
- **En cas de panne.** Si le réglage ne peut pas être lu (panne, colonne absente), la confirmation est demandée comme avant.
- Tests : `tests/test_mcp_perso_autorisation_non_sensibles.py`.

## Cartes de documents dans un client externe

Quand un document créé depuis `/mcp/espace` est terminé, Claude appelle `montrer_documents` avec les liens finaux : la personne voit une carte par fichier (la même que dans Classinus : aperçu, titre, description, « Choisir celle-ci ») au lieu de liens. Une présentation s'ouvre dans le lecteur de Classinus : miniatures, zoom, présenter, téléchargement, puis les couleurs une fois la version choisie. Les autres formats s'ouvrent par leur lien. Aucune carte n'apparaît pendant que le modèle fabrique et corrige.

- Page : `ecrans_mcp/documents.html`, fabriquée depuis `ecrans_mcp/documents/` avec les vrais composants du frontend : `npm install` puis `FRONTEND=/chemin/vers/classinus-frontend npm run build` (le frontend doit avoir ses dépendances installées). À refabriquer quand la carte ou le lecteur changent dans le frontend. `remplacements.tsx` branche ces composants sur les outils du connecteur.
- Côté serveur : `core/ecran_presentation.py`. Outils réservés à la page : `ecran_presentation` (fichier par morceaux), `ecran_carte` (image et texte), `ecran_couleurs`.
- Mots ajoutés par la page : table `textes_ecrans` (français et anglais).
- La consigne d'appeler `montrer_documents` est ajoutée au résultat des outils de génération et de modification de documents, pour les clients externes seulement.

## Widgets interactifs (MCP-UI et MCP Apps)

Un outil MCP peut venir avec un widget interactif (Higgsfield, par exemple). Le backend le lit dans `core/ressources_ui.py` et l’envoie au frontend par un événement `ressources_ui`, séparément du résultat texte, qui reste le repli. Le frontend l’affiche dans une iframe isolée.

Un serveur peut annoncer un widget de deux façons, et les deux sont gérées :

1. **Dans le résultat de l’outil.** Un bloc de contenu dont l’adresse commence par `ui://`. Si le bloc n’a pas de contenu, le backend le lit avec `resources/read` sur la même session.
2. **Sur la définition de l’outil (MCP Apps).** Le champ `_meta.ui.resourceUri`, renvoyé par `tools/list`, sans bloc `ui://` dans le résultat. Le backend garde cette adresse dans la route de l’outil (`widget_ui_uri`), construite depuis le catalogue en cache, donc sans appel réseau de plus par outil. Après l’appel, il lit le contenu avec `resources/read`. Un bloc `ui://` présent dans le résultat reste prioritaire, et un résultat en erreur n’affiche jamais le widget déclaré.

Règles communes aux deux cas :

- Types affichés : `text/html` (y compris `text/html;profile=mcp-app`) et `text/uri-list`. Les autres types sont ignorés et le texte reste.
- La taille et le nombre de widgets sont bornés (`CLASSINUS_MCP_UI_HTML_MAX_OCTETS`, `CLASSINUS_MCP_UI_MAX_PAR_RESULTAT`) et la lecture du contenu a un délai maximal (`CLASSINUS_MCP_UI_DELAI_LECTURE_SECONDES`).
- La fonction se coupe avec `CLASSINUS_MCP_UI_ACTIF=0`. Sans widget, un résultat d’outil n’est jamais modifié.
- Les serveurs ajoutés par l’utilisateur (`connexions/mcp_personnalises.py`) n’affichent pas encore de widget.
- Le frontend laisse un widget ouvrir un lien, changer sa hauteur ou appeler un outil (voir plus bas). `resources/read`, `ui/message`, `prompt` et `intent` sont refusés.

### Appels d’outils depuis un widget

Un widget peut appeler des outils (`tools/call`). Il ne parle jamais au serveur MCP lui-même : le frontend relaie l’appel à `POST /api/widgets/appel-outil` (`api/widgets_outils.py`, règles dans `core/widgets_appel_outil.py`). Chaque widget porte `outil_source`, le nom exposé de l’outil qui l’a affiché (ajouté par `marquer_source` à l’émission de l’événement `ressources_ui`).

- **Même serveur uniquement.** L’outil demandé doit avoir le même préfixe de serveur que `outil_source` et la même adresse dans la table de routage de la personne. Les serveurs ajoutés par l’utilisateur, les outils de l’app téléphone et les outils internes ne sont jamais relayés.
- **Même sensibilité que le chat.** `cle_autorisation_appel` décide. Une lecture (`get_`, `list_`, `search_`...) s’exécute tout de suite. Toute autre action, par exemple lancer une génération qui coûte des crédits, renvoie `{"statut": "confirmation_requise"}` ; le frontend affiche la carte de confirmation du chat puis renvoie l’appel avec `approuve=true`. « Toujours autoriser » réutilise `autorisations_outils_permanentes`. Les actions confirmées sont écrites dans le journal d’actions (`outils.widget_appel_confirme`).
- **Résultat.** Rendu au widget en texte, sans enveloppe interne. Limite : 60 appels par minute et par utilisateur.
- **Erreurs.** Codes stables `WIDGET_APPEL_REFUSE`, `WIDGET_OUTIL_INTROUVABLE`, `WIDGET_APPEL_ECHEC` (français et anglais dans `core/erreurs.py`).
- Limite connue : seul le texte du résultat est renvoyé, pas `structuredContent`.

Tests : `tests/test_ressources_ui.py`, `tests/test_widgets_appel_outil.py`.

## Ajouter une intégration

1. Étudier le protocole OAuth ou MCP documenté par le fournisseur.
2. Ajouter le flux de connexion et la vérification d’identité dans le backend.
3. Stocker les jetons côté serveur avec une séparation stricte par utilisateur.
4. Ajouter les migrations nécessaires et vérifier les politiques d’accès.
5. Ajouter les tests de connexion, de renouvellement et d’échec.
6. N’exposer l’outil au moteur IA qu’après vérification des autorisations et des opérations sensibles.

## Outil d'exécution de code : pousser vers GitHub et publier une page

Ajouté le 4 décembre 2026. Deux actions de `gerer_execution_code` (`core/outils_execution_code.py`) donnent à Classinus les mêmes capacités qu'un assistant de code avec un workspace :

- **`pousser_github`** (`core/push_workspace_github.py`) : envoie vers GitHub tout ce qui a changé dans un dépôt cloné dans le workspace, **en un seul commit**, après une seule confirmation. Le backend lit les fichiers modifiés dans le clone et appelle l'API Git de GitHub (blobs, arbre, commit, référence) avec le jeton OAuth de la personne connectée. Le jeton n'entre jamais dans le workspace. Paramètres : `path` (dossier du clone), `repo`, `branch`, `mode` (`direct` ou `branche_pr`), `commit_message`. En mode `direct`, l'envoi est refusé si la branche a avancé depuis le clone, pour ne jamais écraser un travail parallèle. Les fichiers secrets (`.env`, clés privées) ne sont jamais poussés. Les limites viennent de la configuration d'exécution en base (`max_files_per_push`, `max_push_bytes`, `max_push_file_bytes`), avec des valeurs de repli dans le module.
- **`publier_page`** (`core/publication_page_workspace.py`) : publie une page `.html` du workspace et renvoie un lien public servi par Classinus lui-même, grâce au partage par lien déjà en place (`core/partages_visuels.py`, page `/partage/<id>`). Aucune clé de plateforme et aucun compte tiers. Les feuilles de style, scripts et images locaux sont fondus dans la page. Les autres pages `.html` atteintes par des liens relatifs sont embarquées dans le même document (balise JSON `#dj-pages`, limite `PUBLICATION_PAGES_MAX`, 30 par défaut) : le navigateur change de page à l'intérieur du lien, ainsi que de section (`#...`). Le partage retient la conversation et la page d'origine (colonnes `source_conversation_id`, `source_chemin`) : après chaque `write_file`, `edit_file`, `run_code` ou `run_command`, le site est republié tout seul à la même adresse (`republier_conversation`). Redonner le `share_id` reste possible pour forcer une mise à jour. La route publique `GET /api/partages-visuels/<id>/version` donne la version du lien : les pages ouvertes la relisent pour se recharger. L'adresse de base du lien se règle avec `URL_SITE_PUBLIC` (par défaut `https://classinus.com`). Avec `DOMAINE_SITES` (ex. `classinus.com`), un nom de lien valide devient l'adresse `https://<nom>.classinus.com` (les noms comme `www`, `api`, `staging` sont réservés, voir `NOMS_RESERVES` ; le CORS accepte ces adresses, `core/origines_cors.py`) ; le frontend réécrit la racine du sous-domaine vers `/partage/<nom>` (`vercel.json`) et demande `NEXT_PUBLIC_DOMAINE_SITES`. Contrôle avant publication (`core/controle_page_site.py`) : la page assemblée est ouverte par le navigateur de la boîte sur téléphone et sur ordinateur ; le modèle reçoit la capture et les défauts. Un débordement, un fichier introuvable, une balise viewport absente ou une erreur JavaScript retient la publication tant que le modèle progresse : un nouveau refus n'a lieu que si les défauts mesurés diffèrent de ceux du refus précédent, jusqu'à `PUBLICATION_REFUS_MAX` refus (6, plafond de sécurité). Quand le modèle ne progresse plus (mêmes défauts deux fois de suite) ou atteint le plafond, la page part quand même en ligne et le modèle doit dire clairement à la personne quels défauts restent (19/12/2026). Délai : `PUBLICATION_CONTROLE_DELAI` (90 s). Thème sombre (18/12/2026) : le site suit par défaut le thème de l'appareil du visiteur et porte un bouton clair/sombre pour que celui-ci choisisse lui-même ; Classinus ne lui impose pas son propre thème. Si le code de la page dit gérer le sombre (`light-dark()`, `prefers-color-scheme: dark`, `color-scheme` avec `dark`), le contrôle ajoute une capture en sombre (seconde image et seconde lecture automatique, fichier `apercu-sombre.jpg`), mesure le contraste du texte (sous 2 sur 1, la publication est retenue) et retient aussi la publication s'il n'y a aucun bouton clair/sombre. Un site à un seul thème n'est pas concerné. La méthode de design est jointe à la première page `.html` écrite. Les images lourdes sont réduites en WebP jusqu'à ce que la page tienne dans un lien (lecture jusqu'à `PUBLICATION_IMAGE_LECTURE_MAX`, 15 Mo).
- **Liens et produits** (`core/brouillons_produits.py`) : chaque nouveau lien Classinus est aussi gardé dans Mes produits sans être publié, et reçoit un nom (`/partage/<nom>`) que son propriétaire peut changer (`PUT /api/partages-visuels/<id>/nom`). Le lien par identifiant marche toujours.

**Une action à la fois par workspace** (27 décembre 2026, `core/verrou_workspace.py`) : le verrou est un bail d'une minute, renouvelé tant que le serveur travaille, donc un redéploiement ne bloque plus la conversation. Une action qui trouve le workspace occupé attend son tour jusqu'à 75 secondes avant d'être refusée.

Les deux actions sont dans `OUTILS_SENSIBLES` : elles demandent toujours une confirmation.
