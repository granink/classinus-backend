> [English version](./IA_ET_RAG.md) · **Version française**

# IA, fournisseurs et recherche documentaire

## Orchestration du chat

`core/main.py` expose le point d’entrée du moteur de conversation. L’orchestration s’appuie sur des modules spécialisés pour la construction du prompt, l’historique, le routage des outils, les appels de modèles et la persistance.

**Budget d'actions par réponse** : un tour démarre avec 5 allers-retours d'outils et en gagne 5 de plus à chaque fois qu'il les épuise, tant qu'aucun appel identique n'est répété 3 fois de suite, jusqu'à un plafond absolu. Ce plafond est la ligne `plafond_absolu` de la table Supabase `parametres_outils` (100 depuis le 21/12/2026 ; le code retombe sur 20 si la table n'est pas lisible), gardée 24 heures en cache. Quand il est atteint, le modèle rédige une réponse finale et le bouton « Continuer » reprend le travail. Les résultats d'outils d'un message renvoyés au modèle sont bornés par `CLASSINUS_CHAT_MAX_OUTILS_PAR_MESSAGE` (100 par défaut) : au-delà, le serveur garde les plus récents. Garder les deux valeurs ensemble, sinon un long tour perd ses plus anciens résultats au message suivant.

**Détection des boucles et avertissement avant le plafond** : le code est dans `core/detection_boucle_outils.py`. Trois appels identiques d'affilée arrêtent le tour avant que le troisième ne tourne (comme avant). Un cycle sans progrès (les mêmes 2 ou 3 appels différents qui reviennent 3 fois de suite, chaque fois avec les mêmes résultats) ne coupe jamais le travail : le modèle reçoit seulement un rappel pour changer d'approche ou conclure. Un sondage dont les résultats changent n'est jamais signalé. Environ 5 actions avant le plafond absolu (`CLASSINUS_AVERTISSEMENT_AVANT_PLAFOND`, 0 pour désactiver) le modèle est prévenu une seule fois pour qu'il termine proprement. Ces rappels commencent par « Point d'étape : » et ne sont jamais rejoués quand le bouton « Continuer » ou « Réessayer » reprend le travail. Il n'y a volontairement aucun plafond de jetons ou de coût par tour : il pourrait couper un travail légitime, et le cache de prompt garde déjà les longs tours peu coûteux.

Le comportement par défaut du chat et les fournisseurs premium sont deux chemins distincts. Le détail est dans `core/main.py`, `core/fournisseurs_llm.py` et les adaptateurs associés.

## Fournisseurs

Le dépôt contient des adaptateurs pour plusieurs familles de fournisseurs, notamment Groq, Google Gemini, Anthropic Claude, OpenAI, xAI/Grok, DeepSeek et Meta. Un fournisseur n’est disponible que si sa configuration et ses identifiants sont présents et si son accès est autorisé.

Les identifiants de modèles et les libellés peuvent être configurés dans Supabase. Les catalogues et versions changent : ne pas coder en dur dans la documentation une liste de modèles comme si elle était permanente.

Variables de base relevées dans le dépôt :

- `GROQ_API_KEY`
- `GOOGLE_API_KEY`

Les fournisseurs supplémentaires utilisent leurs propres variables. Voir [RAILWAY_DEPLOY.md](./deployment/RAILWAY_DEPLOY.md) pour la liste opérationnelle recensée.

**Effort de réflexion (tous les modèles, sans exception)** : chaque modèle du sélecteur a ses niveaux d’effort dans `core/efforts_modeles.py`, tirés de la documentation de son fournisseur (vérifiée le 13/11/2026), et l’adaptateur envoie le niveau choisi à l’API (`reasoning_effort`). Quand rien de valide n’est demandé, le niveau le plus léger que le modèle accepte est envoyé : un modèle qui réfléchit par défaut (GLM 5.3 réfléchit par défaut à son niveau maximal, Muse Spark Open à `xhigh`) ne réfléchit donc jamais à pleine profondeur par accident. Un test (`tests/test_adaptateurs_llm.py`, `test_aucun_modele_du_catalogue_sans_effort_branche`) échoue dès qu’un modèle du catalogue n’a pas son branchement d’effort. La règle est dans `CLAUDE.md`. Depuis le 22/11/2026, le niveau choisi part aussi sur le chemin « texte seul » (`generer_reponse_premium` dans `core/fournisseurs_llm.py`, utilisé quand un modèle ne peut pas recevoir ses outils), pour tous les fournisseurs et plus seulement DeepSeek, et DeepSeek V4.1 Flash servi par Vultr reçoit le niveau tel qu’il est choisi, `max` compris : il n’est jamais remplacé en silence. Si Vultr refuse un niveau (erreur 400 ou 422 qui parle d’effort), l’appel repart par la route habituelle (Baseten ou DeepSeek en direct) avec le même niveau, sans mettre Vultr de côté ; sans autre route, l’erreur s’affiche plutôt que de changer le niveau. Tests : `tests/test_effort_texte_seul.py` et `tests/test_vultr_deepseek.py`.

**Lecture de la configuration des modèles (01/12/2026)** : `core/fournisseurs_llm.py` garde la configuration des modèles dans un cache d’environ une minute. Un rafraîchissement faisait 13 lectures Supabase l’une après l’autre (environ 200 ms chacune, presque 3 secondes payées par le tour de chat qui trouvait le cache expiré), et des appels simultanés pouvaient chacun refaire toute la série. Il en fait maintenant 5 (`fournisseurs_llm` et `modeles_llm` avec `select("*")`, `textes_modeles_llm`, `acces_anticipe_modeles`, `deblocages_modeles`), et un seul rafraîchissement part en arrière-plan : une fois la configuration connue, un message du chat ne l’attend jamais (il reçoit tout de suite l’ancienne valeur, selon la règle de `CLAUDE.fr.md`) ; seul le tout premier démarrage attend. Une colonne que la migration n’a pas encore créée manque simplement dans la ligne et se lit avec `.get()`, donc rien ne casse : interrupteurs éteints, route directe. Tests : `tests/test_config_modeles_lectures.py`.

## Cache de prompt et mesure des tokens

Chaque étape d'outil renvoie au modèle tout le contexte (prompt système, outils, historique, résultats d'outils) : l'entrée est le poste de coût dominant. Les fournisseurs ne relisent depuis leur cache que le **début identique** d'une requête, facturé bien moins cher. Le premier octet qui change fait refacturer tout ce qui suit.

**Disposition du prompt** (`core/construction_system_prompt.py`, assemblage dans `core/main.py`) :

1. premier message système : la partie **stable** (plateforme, page de l'agent, skills, connexions, configuration, mémoire, modes) ;
2. l'historique de la conversation ;
3. second message système : la partie **variable** (blocs qui dépendent du message ou de l'écran, date et heure, journal des outils, note d'avancement) ;
4. la question en cours.

Tout nouveau bloc de prompt qui change d'un message à l'autre se place **après** `MARQUEUR_PARTIE_VARIABLE`, jamais avant.

**Cache par fournisseur** :

| Fournisseur | Mécanisme |
|---|---|
| Claude | marqueurs `cache_control` posés par `core/adaptateur_claude.py` (dernier outil, système, fin de l'historique, dernier message). `CLAUDE_CACHE_PROMPT=0` le coupe, `CLAUDE_CACHE_TTL=1h` allonge la durée (défaut 5 min) |
| GPT, Grok | cache automatique ; `prompt_cache_key` stable envoyé par `core/adaptateur_responses.py`. `CACHE_PROMPT_CLE=0` le coupe |
| Meta, Gemini, DeepSeek, GLM, Qwen, NVIDIA | cache automatique du fournisseur, rien à envoyer : seule la stabilité du début compte |

Pour que le début de requête reste identique d'un message à l'autre (tous fournisseurs) : le bloc « MODE COURS » est placé dans la partie variable du prompt, et les outils forcés par le contexte (média ou document joint, historique allégé, canal en direct, code actif) ne sont plus dans la liste d'outils : leur fiche est ajoutée à la fin du prompt et le modèle les appelle par `appeler_outil`. Restent dans la liste : les outils choisis avec le bouton Outils et les outils présents à presque chaque message (`OUTILS_FORCES_CONSTANTS` dans `core/routage_outils.py`).

**Mesure** (`core/usage_llm.py`) : une ligne `[USAGE]` par appel dans les logs de l’application : `entree`, `cache_lu`, `cache_ecrit`, `sortie`, `part_cache`, nombre de messages et d'outils, et trois empreintes (`empreinte_outils`, `empreinte_tete`, `empreinte_debut_historique`). Si les empreintes ne changent pas d'un appel à l'autre mais que `cache_lu` reste à 0, la cause est chez le fournisseur ; si elles changent, c'est le début de la requête qui bouge. Les appels de conclusion forcée et de relecture ne sont pas encore mesurés.

**Outils obtenus par `demander_outils`** : la liste d'outils envoyée au fournisseur ne change plus en cours de tour. Elle vient avant le prompt système et l'historique, donc l'allonger faisait tout relire au prix plein (un tiers des tokens non relus depuis le cache dans les logs de production du 08/11/2026). Les outils trouvés arrivent par leur **fiche** (nom, rôle, paramètres) dans la réponse de `demander_outils`, et le modèle les appelle par l'outil fixe `appeler_outil(nom, arguments)`. Le serveur déballe l'appel avant de l'exécuter (`deballer_appels_appeler_outil`, dans `core/routage_outils.py`) : cartes du chat, approbations, plafonds, journal et détection de répétition ne voient que le vrai outil. Un nom inconnu ou un argument obligatoire manquant renvoie la raison au modèle. Les outils de départ du tour restent appelés directement, et `garder_outils` permet de garder un outil obtenu pour le message suivant, où il devient direct. La définition de `garder_outils` est fixe (plus d'`enum` des noms) : ses noms sont contrôlés côté serveur par `_valider_noms_a_garder`.

**Journal des résultats d'outils** (`core/historique_outils.py`, chantier `cache-prompt-cout-entree`, phase 1) : les résultats des tours précédents forment un journal placé dans la partie variable. Rien n'est coupé à l'arrivée ; seuls les vieux résultats sont remplacés par un rappel d'une ligne (nom de l'outil, taille, début des arguments de l'appel), le résultat complet restant archivé et récupérable avec `rappeler_resultat_outil`. Une phrase unique en tête du journal explique les rappels. Le calcul est **par paliers** : l'historique est rejoué message par message, et quand le volume dépasse le seuil haut on revient d'un coup au seuil bas ; un résultat remplacé le reste, donc le journal ne glisse plus à chaque nouveau résultat. Jamais remplacés : le dernier message qui porte des outils (le travail en cours, dans la limite d'un plafond de 60 000 caractères, voir plus bas), les derniers résultats tant qu'ils tiennent dans le seuil haut, et les consultations de skills et de mémoire les plus récentes. Réglages (variables d'environnement, valeur par défaut entre parenthèses) :

| Variable | Rôle |
|---|---|
| `CLASSINUS_CHAT_JOURNAL_OUTILS_PALIERS` (1) | `0` remet l'ancien calcul à un seul seuil glissant (retour arrière) |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_SEUIL_HAUT` (`SEUIL_CARACTERES_OUTILS_HISTORIQUE`, 12000) | volume au-delà duquel on remplace les plus vieux résultats |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_SEUIL_BAS` (deux tiers du seuil haut) | volume auquel on revient d'un coup |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_DERNIERS_ENTIERS` (3) | derniers résultats gardés entiers, dans la limite du seuil haut |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_PROTEGES` (`gerer_skill,memoire_sommaire,memoire_lire`) | outils jamais remplacés tant qu'ils sont parmi les plus récents |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_PROTEGES_MAX` (2) | nombre de résultats protégés gardés entiers (0 : sans borne) |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_DERNIER_MESSAGE_PLAFOND` (60000) | volume maximal gardé entier dans le dernier message qui porte des outils, du plus récent au plus ancien ; les résultats plus anciens de ce message deviennent des rappels (0 : pas de plafond, tout reste entier, retour arrière) |
| `CLASSINUS_CHAT_RAPPEL_OUTIL_ARGUMENTS` (80), `CLASSINUS_CHAT_RAPPEL_OUTIL_APERCU` (0) | taille des arguments et de l'extrait du début montrés dans un rappel |

Le journal est placé après l'historique : tant qu'il y reste, le palier ne produit pas de gain de cache, seulement un journal stable et plus court. Sur trois vraies conversations d'agent (15 appels d'outils par message en moyenne), la taille moyenne du journal est de 4 à 13 % supérieure à l'ancien calcul sans plafond sur le dernier message, et de 7 à 20 % inférieure avec le plafond de 60 000 caractères, actif par défaut depuis le 02/12/2026. Les chiffres sont en caractères, pas en tokens facturés. À surveiller après l'activation : le taux d'appels répétés de `rappeler_resultat_outil` (3,1 % avant).

## Outils

Les outils sont enregistrés et filtrés par les modules de registre et d’autorisation, notamment `core/registre_outils.py`, `core/mcp_tools.py` et les modules d’exécution spécialisés. Certains appels nécessitent une autorisation explicite et des garde-fous côté serveur.

## Blocs d'affichage riches

En plus des outils, le modèle peut répondre avec des blocs d'affichage que le frontend rend sous forme de cartes. Ce sont des formats de sortie, pas des outils : rien n'est exécuté côté serveur. Leurs consignes sont dans `INSTRUCTIONS_FORMATS_AFFICHAGE` (`core/profils_agents.py`) et couvertes par `tests/test_affichages_riches_prompt.py`.

- `meteo` : météo d'un lieu, conditions actuelles et prévisions par jour.
- `produits` : comparatif côte à côte de deux à quatre produits.
- `etapes` : marche à suivre numérotée.
- `suivi` : deux à quatre questions de suite affichées sous la réponse comme des suggestions cliquables (voir plus bas).

Les chiffres, prix et liens de ces blocs doivent venir d'un outil ou d'une recherche, jamais de la mémoire du modèle.

Les blocs `recette` et `itineraire` ne sont plus décrits au modèle (retirés le 16/12/2026 pour libérer du prompt système), mais le frontend sait toujours les afficher, pour que les messages déjà générés restent lisibles.

### Questions de suite (`suivi`)

Ajouté le 05/12/2026. Le modèle écrit lui-même le bloc `suivi`, comme toute dernière chose de sa réponse, dans le même flux : il n'y a aucun second appel au modèle, donc rien n'attend avant ni après la réponse. La consigne (dans `INSTRUCTIONS_FORMATS_AFFICHAGE`) demande deux à quatre questions courtes dans la langue de la conversation, jamais plus d'un bloc par réponse, et dit au modèle quand s'en passer (salutation, réponse très courte, erreur, échec d'outil, ou quand il attend la réponse de l'utilisateur). Le frontend n'affiche les questions que sous la dernière réponse d'un tour terminé ; un clic place la question dans la zone de saisie sans l'envoyer. Couvert par `tests/test_suivi_questions_prompt.py`. Le client Thonny ne reçoit jamais cette consigne. La partie frontend est décrite dans `docs/AFFICHAGES_RICHES.fr.md` de `classinus-frontend`.

## Embeddings et RAG

Deux usages de la recherche vectorielle sont distingués :

- `core/retriever.py` : récupération de contenus indexés utilisés par le moteur IA.
- `core/bibliotheque_rag.py` : recherche dans la bibliothèque personnelle de fichiers de l’utilisateur.

La vectorisation et le découpage de texte sont partagés via `core/embeddings.py`. Les migrations SQL et les fonctions RPC associées constituent une partie du contrat avec Supabase.

## Indexation

Les outils de traitement et d’indexation se trouvent principalement dans `indexers/`, `core/` et `scripts/`. Avant d’ajouter un nouvel indexeur, identifier le stockage cible, la fonction de recherche vectorielle correspondante et les règles d’accès aux documents.
