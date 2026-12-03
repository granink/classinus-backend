# Coût d'entrée du modèle : cache de prompt

- **Statut** : en cours. Les deux correctifs de cache (mode cours, outils forcés) sont dans `main` depuis le 01/12, à vérifier en production avec les lignes `[USAGE]`. Seconde piste (résultats d'outils lourds) : phase 1 (journal des outils par paliers) dans `main` depuis le 02/12, sans essai préalable sur le staging, et plafond de 60 000 caractères sur le dernier message activé par défaut (décidé par Bourama le 02/12, poussé le 03/12). Pas encore mesuré en production : surveiller le taux d'appels répétés de `rappeler_resultat_outil` (3,1 % avant).
- **Dernière mise à jour** : 2026-12-03 (plafond de 60 000 caractères activé par défaut, recherches web faites)
- **Dépôts concernés** : classinus-backend (le frontend n'est pas touché jusqu'ici)
- **Branche(s)** : `fix/cache-mode-cours-partie-variable` (commit c95fc47) et `fix/cache-outils-forces-comme-demander-outils` (commit 311f1e1), toutes deux basées sur `main` au commit 678ee65. Elles se fusionnent ensemble sans conflit.

## Le but, en langage clair
Les fournisseurs de modèles relisent à bas prix (environ un dixième) le début d'une requête qui n'a pas changé depuis l'appel précédent. Bourama trouvait le coût des tokens d'entrée beaucoup trop élevé : il faut donc que le début de chaque requête (liste d'outils, puis prompt système, puis historique) reste identique d'un message à l'autre, pour que le cache serve.

## Ce qui est déjà fait
Vérifié dans le code de `classinus-backend` :
- Claude : 4 points de cache dans `core/adaptateur_claude.py` (dernier outil, système, fin d'historique, dernier message). Durée de 5 minutes par défaut, 1 heure avec `CLAUDE_CACHE_TTL`. Claude n'est pas branché pour l'instant, donc non mesuré.
- GPT et Grok : clé de cache calculée à partir du modèle et du prompt système. Les autres fournisseurs (Vultr, DeepSeek, Gemini...) comptent sur le cache automatique du fournisseur, sans code dédié.
- Le prompt est coupé en une partie stable (avant l'historique) et une partie variable (après), avec le marqueur `MARQUEUR_PARTIE_VARIABLE` dans `core/construction_system_prompt.py`.
- Depuis le 07/11, la liste d'outils ne change plus en cours de tour : `demander_outils` renvoie des fiches dans la conversation et le modèle appelle les outils par `appeler_outil`.
- Chaque appel écrit une ligne `[USAGE]` (taille lue, part lue depuis le cache, empreintes de la tête, des outils et de l'historique), dans `core/usage_llm.py`.

Mesures dans les logs de production (Coolify, `classinus-prod`), modèle glm-5.3 via Vultr uniquement :
- Boucle de 7 étapes (11 appels) : environ 90 % lu depuis le cache.
- Message suivant dans la même conversation : 0 % au premier appel, alors que 65 secondes seulement s'étaient écoulées. La liste d'outils était passée de 10 à 11 outils (`rappeler_resultat_outil` ajouté dès que les résultats d'outils de l'historique dépassent 12 000 caractères). Cause probable, déduite du code, pas prouvée.
- Conversation de 36 appels : environ 90 % lu depuis le cache. Les chutes viennent des compactages d'historique, où le cache retombe autour de 19 000 à 22 000 tokens (la tête et les outils restent lus).
- Une variation temporaire de l'empreinte de la tête du prompt (4120, puis 5b47, puis 4120) : le bloc « MODE COURS » se trouvait dans la partie stable. Piste, pas confirmée.

Correctifs prêts :
1. `fix/cache-mode-cours-partie-variable` : le texte « MODE COURS : ACTIF ou inactif » passe après le marqueur, donc la tête ne change plus quand un code est rattaché ou détaché. Un test vérifie que la tête est identique dans les deux cas (il échoue sans le correctif).
2. `fix/cache-outils-forces-comme-demander-outils` : les outils forcés par le contexte sortent de la liste d'outils. Ils restent envoyés automatiquement, mais comme un outil trouvé par `demander_outils` : fiche à la fin du prompt, appel par `appeler_outil`, exécution via la table de routage. Les outils choisis par Bourama avec le bouton Outils restent dans la liste. Nouvelle fonction `differer_outils_forces` dans `core/routage_outils.py`, 7 tests.

## Fusion dans `main` (01/12)
- Demande de Bourama du 01/12 au sujet de l'invite d'environ 22 000 tokens sans cache : « corrige cela dans main ».
- Fusionnées : `fix/cache-mode-cours-partie-variable` et `fix/cache-outils-forces-comme-demander-outils`, sans passage préalable par le staging.
- Changement ajouté à la fusion : `gerer_base_connaissance`, `gerer_skill` et `activer_canal_en_direct` restent dans la liste d'outils (`OUTILS_FORCES_CONSTANTS`), car ils accompagnent presque chaque message ; les sortir les aurait fait payer au prix plein à chaque fois.
- Tests : aucun nouvel échec par rapport à `main` (62 tests échouaient déjà avant, non étudiés).
- Pas encore mesuré en réel. Les points 1 à 3 ci-dessous se vérifient maintenant en production. Les points 1 et 7 sont dépassés pour la fusion ; les deux branches n'ont pas été supprimées.

## Ce qui reste à faire
1. Mettre les deux branches sur le staging et rejouer un test sur un modèle Vultr : un message avec une grosse boucle d'outils, puis un message suivant, puis un troisième. Relire les lignes `[USAGE]` (les 500 dernières lignes de Coolify seulement : relire dans les deux minutes). Attendu : une seule chute, puis un retour à un taux élevé.
2. Vérifier qu'un modèle Vultr appelle bien les outils forcés par `appeler_outil` (code actif, média joint, historique allégé...). Risque : un modèle appelle moins bien un outil dont il ne voit pas le schéma dans sa liste.
3. Mesurer la taille des fiches des outils forcés. Elles sont payées au plein tarif à chaque message (partie variable), au lieu d'être relues depuis le cache.
4. Rendre stable la présence de `garder_outils` dans la liste (elle dépend encore de ce que le routeur ou l'utilisateur ajoute).
5. Autres pistes à vérifier : le sommaire de mémoire, le catalogue de skills et la configuration sont dans la partie stable et la changent quand ils changent ; l'allègement de l'historique réécrit d'anciens messages ; la durée de cache de 5 minutes de Claude.
6. Mesurer Claude, GPT, Grok et Gemini quand ils seront branchés.
7. Fusionner dans `main` après la validation de Bourama, puis supprimer les deux branches.

## Seconde piste (29/11) : les résultats d'outils lourds

### Ce qui est mesuré (Supabase de production, table `historique_conversations`, 30 derniers jours)
Tailles stockées en caractères, pas en tokens facturés. Le champ `meta.outils` contient à la fois la copie d'affichage (`resultat`) et la copie complète (`resultatComplet`), donc ces chiffres surestiment ce qui part au modèle. Ils montrent surtout les proportions.
- 361 conversations, 1 341 réponses de l'IA. Texte des messages : 2,0 millions de caractères. Résultats d'outils : 33 millions, soit environ 16 fois plus.
- L'historique texte n'est pas le gros poste : médiane de 3 576 caractères par conversation, 90 % sous 16 425, seulement 12 conversations au-dessus du seuil de 40 000.
- Les résultats d'outils sont très inégaux : médiane de 610 caractères par conversation, mais 10 % des conversations dépassent 177 000, et les plus grosses vont de 1 à 3,2 millions.
- Gros producteurs (moyenne de la copie complète, maximum) : `gerer_execution_code` avec `run_command` (1 252 appels, 2 604, max 20 000), `read_file` (649 appels, 5 539, max 20 000) et `search_files` ; `tavily_search` (151 appels, 14 629, max 60 039) ; les logs lus via Coolify (31 appels, 29 276, max 60 040) et Render (42 appels, 11 141) ; `gerer_skill` en consultation (177 appels, 5 701) ; `gerer_depot_github` en `lire_fichier` (284 appels).
- Les 500 dernières lignes de logs de `classinus-prod` (10 minutes, 29/11 vers 1 h) ne contenaient aucun appel de chat, donc aucune ligne `[USAGE]` : le coût réel en tokens n'est pas mesuré.

### Ce que le code fait aujourd'hui (lu sur `main`)
- `core/historique_outils.py` : les résultats d'outils des tours précédents forment un journal ajouté au message système. Budget de 12 000 caractères (`SEUIL_CARACTERES_OUTILS_HISTORIQUE`). Au-delà, les plus anciens sont remplacés par un rappel et le modèle peut les redemander avec `rappeler_resultat_outil`.
- Les outils du dernier message qui en porte restent toujours entiers, jusqu'à 60 000 caractères chacun (`PLAFOND_RESULTAT_OUTIL_HISTORIQUE`).
- Ce journal est dans la partie variable du prompt, après l'historique : il est donc payé plein tarif à chaque message, et sa coupure glisse à chaque nouveau résultat.
- Le rappel actuel ne dit que « Outil déjà exécuté : nom ». Il n'indique ni les arguments (requête, chemin du fichier), ni la taille, ni un extrait.
- Avant le 27/09, un petit modèle condensait les vieux résultats. C'était refait à chaque dépassement du seuil, donc trop cher, et c'est devenu le simple rappel actuel.
- Dans un tour, chaque résultat d'outil est renvoyé au modèle à chaque étape suivante.

### Ce que disent les recherches (lues le 29/11, certains articles seulement en partie)
- Effacer les vieux résultats d'outils est la forme la plus légère de compaction (Anthropic). Effacer invalide le cache : il faut effacer rarement et beaucoup d'un coup, en gardant les derniers résultats et en excluant certains outils.
- Manus : contexte en ajout seulement, préfixe stable, compression réversible (on retire le contenu mais on garde le chemin ou l'URL).
- Étude « The Complexity Trap » : masquer les vieilles observations coûte environ deux fois moins que l'agent brut et résout autant de tâches qu'un résumé par un modèle. Un mélange des deux gagne 7 à 11 % de plus.
- ACON (Microsoft) et FocusAgent : un petit modèle condense les observations au-dessus d'un seuil, de 26 à 54 % de tokens en moins pour ACON, plus de 50 % pour FocusAgent, avec une réussite proche du contexte complet. Limites : latence, cache invalidé, évalué surtout sur des modèles GPT et des bancs d'essai contrôlés.
- Étude sur l'instabilité de la compression (préliminaire) : toute compression fait moins bien que le contexte complet, et garder les actions récentes telles quelles est le plus sûr.
- Étude PHREEQC : lire par index au lieu de tout inclure ne coûte presque rien à Claude, mais jusqu'à 11 points à GPT-5.1. À tester modèle par modèle, et inclure en entier ce qui tient dans le contexte.
- Anthropic, système multi-agents : le résumé par des sous-agents perd de l'information (« téléphone arabe »). Parade : garder le résultat complet ailleurs et ne passer qu'une référence.
- Aucune de ces études ne porte sur GLM, DeepSeek, des élèves ou le français : aucun gain chiffré n'est garanti pour Classinus avant un test.

### Architecture proposée (pas encore validée par Bourama, aucun code écrit)
Règle de base : le résultat complet est toujours stocké, le modèle le voit en entier à l'arrivée, le récent reste entier, on n'allège que l'ancien.
1. Résultats protégés, jamais allégés : consultations de skills, lectures de mémoire, fichier de code en cours de travail, derniers résultats (départ à 3, à régler).
2. Rappel enrichi pour un vieux résultat : nom de l'outil, arguments, taille, 300 premiers caractères, comment le redemander. Gratuit.
3. Résumé par un petit modèle, seulement pour les gros vieux résultats (environ 10 000 caractères et plus : recherches web, pages, logs, documents longs). Écrit une seule fois, guidé par la question de l'utilisateur, stocké, jamais appliqué au code, aux erreurs de logs ni aux skills. Le complet reste récupérable.
4. Allègement par paliers : le journal ne change que quand il dépasse un seuil haut (départ vers 24 000 caractères), puis il est ramené d'un coup à un seuil bas (départ vers 8 000), pour ne pas casser le cache à chaque message. Chiffres de départ, à ajuster après le test.
5. Phase 2 : outil « relis ce résultat en répondant à cette question » (le grand modèle interroge le petit) ; journal en ajout seulement pour le cache (risqué à cause de GLM, seulement si les mesures le justifient).
Garde-fous : seuils réglables par variables d'environnement avec retour arrière, branche puis staging, rejeu de vraies conversations longues (58 à 114 messages) avec et sans le changement pour chaque modèle utilisé, comparaison des réponses et des lignes `[USAGE]`, fusion dans `main` seulement après validation de Bourama.

### Phase 1 réalisée (29/11), fusionnée dans `main` le 02/12 (ancienne branche `feat/journal-outils-paliers`, commit `5e17e27`)
Fichiers : `core/historique_outils.py`, `core/plafonds_reglables.py`, `core/outils_rappel_resultats.py`, tests dans `test_journal_outils_paliers.py` (30 tests au total avec `test_historique_outils_complet.py`, tous verts en local), doc dans `docs/IA_ET_RAG.fr.md` et `docs/IA_ET_RAG.md`. Les autres tests du dépôt n'ont pas pu tourner ici (paquet `supabase` absent, pas de réseau pour l'installer).
- Rappel : une ligne par résultat remplacé (nom, taille, début des arguments), une phrase unique en tête du journal pour expliquer comment redemander. L'extrait du début est coupé par défaut (0).
- Paliers : l'historique est rejoué message par message, seuil haut 12 000 caractères (l'ancien seuil), seuil bas deux tiers du haut, un résultat remplacé le reste.
- Protégés : dernier message qui porte des outils, derniers résultats (3, dans la limite du seuil haut), et les 2 consultations les plus récentes de `gerer_skill`, `memoire_sommaire`, `memoire_lire`.
- Retour arrière : `CLASSINUS_CHAT_JOURNAL_OUTILS_PALIERS=0`. Tous les seuils sont réglables par variables d'environnement (liste dans `docs/IA_ET_RAG.fr.md`).
- La recherche par `rappeler_resultat_outil` tient maintenant compte des arguments de l'appel.

Mesure sur 3 vraies conversations d'agent de la production (8fb4cd86, 0f879633, b6ac3aef, tailles et noms d'outils lus dans Supabase, contenu rejoué synthétiquement), moyenne du journal par message : environ 15 appels d'outils par message (jusqu'à 55), des centaines de rappels, et le dernier message toujours entier.
- Premier essai (rappel long avec extrait de 200 caractères) : 15 à 43 % plus gros que l'ancien. Cause : les centaines de rappels pèsent plus que les résultats entiers. Corrigé par un rappel court.
- Sans outils protégés, le nouveau calcul est équivalent à l'ancien. Les consultations de skills gardées entières à vie ajoutaient 27 à 62 %. Corrigé par la borne de 2 résultats protégés.
- Réglages par défaut finaux : 4 à 13 % plus gros que l'ancien (prix de la protection des skills et des paliers).
- Avec un plafond de 60 000 caractères sur le dernier message qui porte des outils : 7 à 20 % plus petit que l'ancien en moyenne, et jusqu'à 40 % en pic.
- Limite de la mesure : tailles en caractères, pas en tokens facturés ; contenu rejoué synthétiquement ; trois conversations seulement.

Constat honnête : le journal est placé après l'historique, donc les paliers ne produisent aucun gain de cache dans la disposition actuelle. Ils rendent le journal stable et ne le font pas grossir. Le vrai gain vient de l'allègement du dernier message (plafond) et des couches suivantes (résumé des gros vieux résultats par un petit modèle, ou journal en ajout seulement).

### Fusion de la phase 1 dans `main` (02/12)
- Demande de Bourama du 02/12 : « met le dans main », après avoir compris que la phase 1 rend l'allègement plus sûr mais ne baisse pas la facture à elle seule.
- Le commit `5e17e27` a été repris sur `main` (82e1792) sans conflit, sans passage par le staging. L'ancienne branche `feat/journal-outils-paliers` n'est pas supprimée.
- Tests : 63 réussis en local (`test_prompt_cache.py`, `test_outils_forces_differes.py`, `test_demander_outils_boucle.py`, `test_consignes_outils.py`, `test_journal_outils_paliers.py`, `test_historique_outils_complet.py`), après installation de `requirements.txt`.
- Effet attendu avec les réglages par défaut : journal 4 à 13 % plus gros que l'ancien, aucun gain de cache. Le vrai gain demande le plafond de 60 000 caractères sur le dernier message (activé ensuite, voir la section suivante) ou la phase 2.
- Retour arrière immédiat : `CLASSINUS_CHAT_JOURNAL_OUTILS_PALIERS=0`.
- À faire ensuite, un par un : mesurer en production avec les lignes `[USAGE]` et le taux de répétition (3,1 % avant), puis phase 2 morceau 1 (outil « relire avec une question »).

### Garde-fou et comparaison avec Claude (29/11)
- Risque soulevé par Bourama : si l'IA ne voit plus un résultat, elle peut refaire le même travail. Mesure actuelle (production, 30 jours, avec le seuil de 12 000 caractères) : 157 appels d'outils sur 5 038 (3,1 %) sont identiques (même outil, mêmes arguments) à un appel déjà fait plus tôt dans la même conversation. Ce taux inclut des relectures légitimes (après une modification, par exemple). `rappeler_resultat_outil` a été appelé 32 fois sur la même période. Ce taux de répétition est proposé comme garde-fou : le mesurer avant et après sur le staging, et desserrer les réglages s'il monte. Requête : appels dont (conversation, outil, empreinte des arguments) a déjà paru dans un message assistant plus ancien, hors `demander_outils`, `garder_outils`, `commenter`, `rappeler_resultat_outil`.
- Historique du dépôt : le seuil de 12 000 caractères existe depuis le commit du 14/09 et n'a pas été changé d'après ce qui est visible ; le 27/09, le résumé par un petit modèle a été remplacé par le rappel d'une ligne et `rappeler_resultat_outil`. La raison de l'augmentation évoquée par Bourama (l'IA qui reprenait les mêmes choses) n'est pas retrouvée dans l'historique visible.
- Taille du dernier travail (90 messages avec outils sur 3 conversations) : médiane 40 364 caractères, 75 % sous 76 022, 90 % sous 138 293, maximum 213 292. Part des messages au-dessus de 30 000 : 54 %, de 60 000 : 39 %, de 100 000 : 18 %. Environ 100 000 caractères valent 25 000 à 30 000 tokens (ordre de grandeur).
- Comparaison avec la session Claude Code qui a fait ce travail : les vieux résultats d'outils y sont remplacés par un marqueur « cleared », l'appel (outil et arguments) reste visible, les conclusions restent dans le texte, les résultats récents restent entiers, et pour retrouver un résultat il faut relancer l'outil. La partie ancienne ne change pas d'un message à l'autre (ajout seulement), donc elle peut être relue depuis le cache. Classinus avec la phase 1 : même principe pour l'allègement, avec en plus la récupération sans relancer l'outil, mais le journal est reconstruit à chaque message dans la partie variable et n'est jamais mis en cache.
- Valeur de plafond retenue pour le dernier message : 60 000 caractères, simple point de départ, pas une valeur démontrée. Elle ne touche que les plus gros messages, et seulement leurs résultats les plus anciens.

### Phase 2, comparée (29/11), rien n'est écrit
- Morceau 1 : outil « relis ce résultat en répondant à cette question » (un petit modèle lit le résultat stocké et ne renvoie que la réponse ciblée, sans relancer l'outil). Sûr pour le cache, utile surtout pour les gros résultats (logs d'environ 29 000 caractères, recherches web). Risque : question mal posée, donc réponse incomplète ; le complet reste récupérable. Coût : un petit appel de modèle à chaque usage.
- Morceau 2 : journal en ajout seulement, c'est-à-dire remettre les résultats dans la suite des messages au lieu de les reconstruire dans la partie variable. C'est le plus gros gain de cache (skills lus, gros résultats déjà utilisés). Risque moyen : le 06/11, ce format a été retiré parce que certains modèles (GLM) recopiaient les blocs de résultats dans leur réponse (`core/historique_outils.py` et `core/main.py`). Il faudrait un test de non-régression avec GLM et un nettoyage par grands paliers (chaque nettoyage invalide le cache à partir de ce point).
- Ordre recommandé : morceau 1 d'abord ; morceau 2 seulement si l'essai de la phase 1 sur le staging montre que le coût reste trop haut.

## Décisions prises par Bourama
- Se concentrer sur les modèles Vultr, car Claude n'est pas branché.
- Pour les outils forcés : « les envoyer comme s'ils étaient un outil trouvé par demander_outils », et pas arrêter de les envoyer automatiquement.
- Aucune décision encore sur le stockage des lignes `[USAGE]` dans Supabase (proposé, pas tranché).
- 29/11, sur les résultats d'outils : il ne faut pas couper ou tronquer seulement pour baisser la facture, il ne faut pas non plus nuire au travail du modèle (exemple donné : un résultat de recherche web limité ou coupé peut limiter les résultats du modèle). Il préfère « couper et garder » (alléger tout en gardant le complet récupérable) à tronquer.
- 29/11 : il a demandé d'étudier l'idée qu'un plus petit modèle lise les résultats d'outils et ne donne au grand que ce dont il a besoin, le grand pouvant redemander. Étudiée, intégrée à l'architecture proposée (couches 3 et phase 2).
- 29/11 : il a demandé de mettre ce chantier à jour, puis a validé l'architecture proposée (« oui je valide maintenant première phase go ») : phase 1 lancée, couches 1, 2 et 4.
- 29/11 : il craint que couper les vieux résultats fasse refaire à l'IA les mêmes choses (il dit avoir augmenté une limite pour cette raison). Il a aussi demandé de comparer ce qu'on veut faire avec ce que fait Claude dans cette session, et la phase 2 avec la phase 1. Aucune décision encore sur le plafond du dernier message ni sur le nombre de skills gardés entiers.

### Plafond de 60 000 caractères activé par défaut (décidé le 02/12, poussé le 03/12)
- Décision de Bourama le 02/12 (« ok go fait le »), après lui avoir expliqué avantages et inconvénients et lui avoir demandé de choisir entre activer le plafond et vérifier d'abord le cache Vultr : il a choisi d'activer.
- Changement : `JOURNAL_OUTILS_DERNIER_MESSAGE_PLAFOND` passe de 0 à 60000 dans `core/plafonds_reglables.py` (variable `CLASSINUS_CHAT_JOURNAL_OUTILS_DERNIER_MESSAGE_PLAFOND`). Au-delà de 60 000 caractères dans le dernier message qui porte des outils, les résultats les plus anciens de ce message deviennent des rappels d'une ligne, du plus ancien au plus récent. Le complet reste récupérable avec `rappeler_resultat_outil`.
- Retour arrière : `CLASSINUS_CHAT_JOURNAL_OUTILS_DERNIER_MESSAGE_PLAFOND=0` (tout reste entier, comme avant).
- Tests : 3 tests ajoutés dans `test_journal_outils_paliers.py` (défaut à 60000, sous le plafond tout reste entier, au-dessus les plus anciens sont remplacés, plafond à 0 garde tout). 114 tests réussis en local, fichier par fichier. Lancés ensemble, `test_completion_outils.py` pose un module factice `constantes_agent` qui casse l'import des autres, et il faut des variables `SUPABASE_URL` et `SUPABASE_SECRET` factices pour les charger. Ce n'est pas lié au changement.
- Doc mise à jour en français et en anglais : `docs/IA_ET_RAG.md` et `docs/IA_ET_RAG.fr.md`.
- Limites connues : chiffres en caractères et non en tokens facturés, sur 3 conversations seulement, avec un rejeu synthétique. Aucune étude sur GLM ni DeepSeek avec des résultats effacés, ni en français.
- Garde-fou à suivre : taux d'appels répétés de `rappeler_resultat_outil` (3,1 % avant, 157 sur 5 038). S'il monte nettement au-dessus de 3 à 4 %, desserrer le plafond (par exemple 100 000) ou le remettre à 0.

### Recherches web sur l'architecture (02/12)
Faites à la demande de Bourama pour affiner la décision. Sources surtout des billets et des préprints, donc des indices, pas des preuves.
- Déporter les gros résultats et ne laisser qu'un pointeur est courant : Deep Agents (LangChain) déporte au-delà de 20 000 tokens et garde un chemin et un aperçu des 10 premières lignes ; Haystack propose des seuils par outil (4 000 ou 8 000 caractères en exemple), un aperçu de 200 caractères et une variante qui attend la compaction pour laisser les résultats récents entiers. Notre choix est proche de cette variante. Leurs seuils sont par résultat, le nôtre porte sur le total du dernier message.
- Cache : « Don't Break the Cache » (arXiv 2601.06007) trouve 41 à 80 % d'économie selon le fournisseur, recommande de mettre le contenu dynamique à la fin et de garder les outils stables, et note que résumer ou élaguer d'anciens appels casse le cache. Cela confirme les deux correctifs du 01/12. « Cache Engineering for Agents » (arXiv 2610.28577, préliminaire) trouve qu'élaguer le texte ne fait pas forcément économiser (environ 1,85 fois la référence dans son test pour les 12 derniers résultats gardés). Notre journal étant déjà payé plein tarif, ce piège pèse probablement moins ici, non démontré.
- Couche 3 (résumé par un petit modèle) : « Where Do the Tokens Go » (arXiv 2610.11602) mesure des effets très variables sur le coût, de moins 43 % à plus 33 %, avec parfois une baisse de réussite. À reculer.
- Interroger un résultat stocké avec une question ciblée est présenté comme une alternative sans perte, mais la source est un message de forum et un test de 20 requêtes. Indice pour la phase 2 morceau 1.
- Prix du cache : Z.ai facture GLM 5.3 et 5.4 à 0,26 $ en cache contre 1,40 $ par million de tokens (environ 81 % de remise). DeepSeek met en cache les préfixes identiques automatiquement, sans garantie de réussite. Une seule source (mesures du 14/06/2026) dit que la remise dépend de l'hébergeur et que `cached_tokens` peut afficher 0 alors que la remise est appliquée. Pour Vultr, la page lue ne parle pas du cache : le prix réel payé sur nos modèles reste non vérifié.
- Conséquences retenues : plafond de 60 000 cohérent avec l'ordre de grandeur des sources, aucune source ne le valide pour GLM ni le français ; couche 3 reculée ; phase 2 morceau 1 reste le prochain pas sûr pour le cache ; phase 2 morceau 2 (journal en ajout seulement) porte le gros gain de cache mais demande un test GLM avant ; pour mesurer le cache Vultr, comparer le coût d'un appel à froid et d'un appel à chaud plutôt que de se fier au champ `cached_tokens`.

## Points ouverts
- Stocker les lignes `[USAGE]` dans Supabase pour garder l'historique des mesures, au lieu de dépendre des logs de Coolify ?
- Le plafond de 60 000 caractères est actif depuis le 03/12. Faut-il le desserrer ou le garder ? À trancher après quelques jours de mesure du taux d'appels répétés.
- Garder 2 consultations de skills entières (défaut) ou moins ? Chaque skill gardé entier alourdit le journal.
- Faut-il essayer la branche sur le staging puis rejouer de vraies conversations (réponses avant et après, lignes `[USAGE]`) avant toute fusion dans `main` ? Aucune fusion sans la validation de Bourama.
- Quand passer à la couche 3 (résumé des gros vieux résultats par un petit modèle) ?
- Vérifier le vrai prix du cache chez Vultr avec un appel à froid et un appel à chaud sur un modèle GLM ou DeepSeek (proposé, Bourama a choisi d'activer le plafond d'abord).
- Phase 2 : commencer par le morceau 1 (relire avec une question) avant le morceau 2 (journal en ajout seulement) ? Recommandé, pas décidé.
- Quels outils faut-il protéger de tout allègement, en plus des skills, de la mémoire et du code en cours ?
- Faut-il faire tourner le test de rejeu sur tous les modèles proposés dans le sélecteur ou seulement sur ceux de Vultr ?
- Faut-il aussi passer les outils de mémoire toujours disponibles par ce chemin ? Pour l'instant ils restent dans la liste, car cette liste est constante.

## Pour l'IA qui reprend ce chantier
- Seconde piste (résultats d'outils) : la phase 1 est dans `main` depuis le 02/12 (demande de Bourama : « met le dans main »). Le plafond de 60 000 caractères sur le dernier message est actif par défaut depuis le 03/12 (décision de Bourama). Ne pas passer à la couche 3 sans sa validation, et ne jamais tronquer un résultat que le modèle n'a pas encore utilisé. Refaire les mesures Supabase avant de se fier aux chiffres du 29/11, et relire des lignes `[USAGE]` réelles dès qu'un chat tourne en production ou sur le staging.
- Vérifier d'abord que les deux branches existent toujours et où en est `main` (il bouge vite) ; rebaser si besoin.
- Lancer les tests avec `PYTHONPATH=.:core` : `test_prompt_cache.py`, `test_outils_forces_differes.py`, `test_demander_outils_boucle.py`, `test_consignes_outils.py`, `test_historique_outils_complet.py`. `test_boucle_adaptateurs.py`, `test_completion_outils.py` et `test_outils_memoire_eleve.py` échouaient aussi sur `main` dans l'environnement de la session précédente (non investigué).
- Ne pas affirmer que le cache fonctionne ou non pour un fournisseur sans lignes `[USAGE]` réelles de ce fournisseur.
- Dans `main.py`, la fonction `chat` utilise la liste d'outils pour savoir si les trois outils d'historique sont proposés (`noms_outils_tour`) : les outils différés y sont comptés exprès, ne pas le retirer.

## Sources de la seconde piste (consultées le 29/11)
- Anthropic, édition du contexte : https://platform.claude.com/docs/en/build-with-claude/context-editing
- Anthropic, context engineering pour agents : https://anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Anthropic, système de recherche multi-agents : https://www.anthropic.com/engineering/multi-agent-research-system
- Manus, leçons de context engineering : https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus
- OpenAI, compaction : https://developers.openai.com/api/docs/guides/compaction
- The Complexity Trap : https://arxiv.org/abs/2508.21433
- ACON : https://arxiv.org/abs/2510.00615
- FocusAgent : https://arxiv.org/abs/2510.03204
- Instabilité de la compression : https://arxiv.org/pdf/2608.06503
- Résultats d'outils et précision des agents : https://arxiv.org/pdf/2610.26836
