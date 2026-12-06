# Tâches du chantier : le chat ne doit rien attendre avant la question

Dernière mise à jour : 2026-12-02 (groupe A livré sur main, temps par étape écrits). Cocher une case seulement quand c'est fait ET vérifié. Travail fait directement sur main (décision de Bourama le 02/12).

Décisions de Bourama du 02/12 : go sur l'ordre A et C, puis échauffement, puis B. Le code actif et les comportements reçus par code sont désactivés (`codes` masqué dans `core/fonctions_desactivees.py`) : ils sortent du groupe B, seule la configuration (règles, styles, procédures et comportements de l'étudiant) reste utilisée.

Déjà livré sur main par une autre session (commit cdc5ec5, 02/12 02h00) : `core/prechauffage_arrivee.py`, qui prépare à l'arrivée les serveurs MCP personnalisés et l'état des connexions. Cela couvre ces deux lignes de la section 3 et du groupe B.

## 0. Préparation
- [x] Diagnostic dans les journaux de production (serveur Francfort, Supabase Californie)
- [x] Chantier créé dans le dépôt (RESUME.md, MESURES.md)
- [x] Étape 1 : liste de tout ce que le chat lit avant la question (LISTE_LECTURES.md)
- [x] Bourama valide l'ordre de travail (groupes A et C d'abord, puis B), 02/12
- [x] Vérifié : `choisir_comportements_pertinents` est un appel de modèle (Groq, petit modèle, délai maximum 10 s), bloquant, appelé à chaque message dès qu'il reste au moins un candidat avec description (procédures et comportements de la configuration). À sortir du chemin de la question (groupe D).
- [x] Vérifié : `obtenir_sections_guide` lit la table `guide_sections` (cache 5 min, relecture bloquante à l'expiration, pas d'invalidation en dehors du délai). `obtenir_etat_editeur` ne lit que la mémoire du serveur, aucune lecture de base : rien à faire.
- [x] Retiré : la lecture du rattachement actif (`rattachement_actif_pour_prompt`) quand `codes` est masqué. Elle ne servait qu'au code actif, aux comportements reçus et aux notions de programme, qui rendent tous vide sans lire la base. Une lecture Supabase en moins par message (cache 5 min).
- [ ] Faire l'inventaire des invalidations de cache déjà existantes (ex. comportements reçus)
- [ ] Vérifier les limites du plan Supabase pour les notifications en direct (connexions, messages)
- [ ] Ajouter des temps par étape dans les journaux (avant toute modification, pour mesurer le gain). Écrit le 02/12 (`core/chrono_etapes.py`, lignes `TEMPS_ETAPES avant_chat` et `TEMPS_ETAPES chat`, test `test_chrono_etapes.py` passé). Reste à cocher quand la ligne apparaît dans les journaux de production après déploiement.

## 1. Groupe A : commun à tous (mémoire du serveur)
- [x] Consigne de base de l'agent (page Notion) : rafraîchie en arrière plan, jamais en bloquant un message (core/configuration.py, outil commun core/cache_arriere_plan.py)
- [x] Outils des serveurs MCP de la plateforme : rafraîchis en arrière plan à l'expiration (core/mcp_tools.py : catalogues, serveurs et outils disponibles, réglages de budget des outils)
- [x] Réglage `distributeur_debloque` de l'agent : gardé en mémoire (core/reglages_agent.py), relu en arrière plan toutes les 10 min en attendant les notifications (section 5)
- [x] Skills officiels : gardés en mémoire, relus en arrière plan (core/skills_catalogue.py), notification à brancher en section 5
- [x] Lecture de `routeur_outils_auto` : chemin mort (routeur désactivé), conservée mais servie depuis la mémoire, plus jamais lue en bloquant
- [x] Tests automatiques ajoutés (test_cache_arriere_plan.py, test_reglages_agent.py), tests existants liés au groupe A au vert
- [ ] Tester sur staging, comparer les temps avant et après
- [ ] Livrer en production

## 2. Groupe C : propre à la conversation
(Codé et testé le 02/12/2026 : test_conversation_sans_attente.py. Limite connue : si le serveur tourne en plusieurs copies, un clic fait sur une copie n'arrive aux autres qu'à l'expiration du délai de secours ; les notifications de la section 5 règleront cela.)
- [x] Mode actif, persona pédagogique, guide actif, mode source : gardés en mémoire par conversation et par personne, mis à jour par le clic qui les change, relus en arrière plan à l'expiration (le tout premier message d'une conversation lit encore la base ; le chargement à l'ouverture viendra avec l'appel d'échauffement, section 3). Sections du guide (`guide_sections`) : même principe
- [x] Outils retenus au tour précédent : gardés en mémoire, mis à jour à la fin de chaque tour (core/routage_outils.py), relecture de secours en arrière plan toutes les 60 s
- [x] Plus aucune relecture bloquante à l'expiration d'un cache (groupes A et C ; restent ceux du groupe B)
- [ ] Tester sur staging, comparer les temps avant et après
- [ ] Livrer en production

## 3. Appel d'échauffement à l'ouverture de l'appli
Découverte du 02/12 : pas de route ni de changement d'appli à faire. Le serveur préchauffe déjà dès la première requête connectée d'une série (api/auth.py, core/prechauffage_arrivee.py), donc les trois versions de l'appli en profitent sans rien changer. Étendu le 02/12 : palier de la personne, et le commun à tous (consigne de base, skills officiels, outils de la plateforme, réglage de l'agent), chargé aussi au démarrage du serveur.
- [x] Préchauffage à l'arrivée étendu (palier, commun) et au démarrage du serveur (commun)
- [x] Sommaire de la mémoire préchauffé à l'arrivée
- [x] Skills de la personne (02/12, poussé sur main, à mesurer) : catalogue, préférence « ne plus proposer » et mises à jour de skills publics gardés en mémoire par identifiant d'utilisateur (core/cache_skills_personne.py, skills_catalogue.py, skills_publics.py), préchauffés à l'arrivée, oubliés à chaque création, modification, suppression, ajout d'une copie, mise à jour d'une copie et changement de préférence, sur la copie qui agit ; autre copie au plus tard après 120 s ; l'écran et l'outil des mises à jour relisent la base. Tests test_skills_personne_en_memoire.py. Les échecs vus en lot large (test_synchro_skills_demarrage, test_video_reessayer, test_skills_publics en isolation) existent aussi sans ce changement.
- [x] Comportements de l'étudiant (la configuration) (02/12, poussé sur main, à mesurer) : gardés en mémoire par agent et personne, rafraîchis en arrière-plan au lieu de bloquer toutes les 2 minutes, préchauffés à l'arrivée, oubliés à chaque écriture (ajout, import, modification, suppression, activation, attache, portée). L'écran Configuration, l'outil de gestion et le serveur MCP de l'espace relisent la base (frais=True). Tests test_comportements_en_memoire.py
- Bug trouvé en route et corrigé : le chat lisait ce module sous le nom court `comportements_etudiants` et l'API sous `core.comportements_etudiants`, donc deux copies et deux caches ; une modification ne vidait jamais ce que le chat lisait (jusqu'à 2 minutes de retard). Les deux noms désignent maintenant la même copie (alias de module, comme canal_temps_reel). À surveiller : d'autres modules lus sous les deux noms peuvent avoir le même défaut.
- [ ] Comportements REÇUS par code (codes_partage.lister_comportements_recus) : dépendent du mode actif de la conversation, donc pas préchauffables à l'arrivée ; même cache de 2 minutes bloquant, à traiter à part si les mesures le montrent
- [ ] Route backend d'échauffement par utilisateur (charge tout ce qui le concerne, ne bloque rien)
- [ ] Frontend : l'appeler dès que l'utilisateur ouvre l'appli (web, PC, mobile natif, les trois versions)
- [ ] Cas du message envoyé avant la fin de l'échauffement : la question part avec ce qui est prêt
- [ ] Cas du redémarrage du serveur : mémoire vide, question non bloquée
- [ ] Tester sur staging, puis livrer

## 4. Groupe B : propre à la personne (précautions maximales)
- [ ] Mémoire strictement rangée par identifiant d'utilisateur, avec un test qui prouve qu'une personne ne voit jamais les données d'une autre
- [x] Palier de déblocage des modèles (02/12, poussé sur main, à mesurer) : gardé en mémoire par identifiant d'utilisateur (core/deblocage_paliers.py), chargé à l'arrivée par le préchauffage, la date de fin est recalculée à chaque appel, oublié tout de suite par debloquer et revoquer sur la copie qui agit, autre copie au plus tard après 120 s. Tests test_deblocage_paliers.py. Détail de départ : il est propre à la PERSONNE et n'a rien à voir avec le message. À charger à l'ouverture de l'appli (échauffement), gardé en mémoire par identifiant d'utilisateur, mis à jour par les actions de déblocage. Aujourd'hui `_resoudre_modele_force` le relit à chaque message, sans mémoire : c'est une des lectures à enlever du chemin de la question
- [ ] Skills de la personne, préférence "ne plus proposer", mises à jour de skills publics
- [x] Connexions et MCP personnalisés : déjà couverts par le préchauffage de main (cdc5ec5), à mesurer
- [ ] Comportements de l'étudiant (la configuration seulement : les comportements reçus par code sont désactivés, hors chantier)
- [x] Code actif et rattachements de l'élève : désactivés (`codes` masqué), plus rien à charger
- [x] Sommaire de la mémoire (02/12, poussé sur main, à mesurer) : gardé en mémoire par identifiant d'utilisateur (core/memoire_eleve.py), chargé à l'arrivée, oublié à chaque écriture (modèle, écran Ma mémoire, suppression) sur la copie qui agit, autre copie au plus tard après 120 s. L'outil memoire_sommaire relit toujours la base. Tests test_memoire_sommaire_en_memoire.py
- [ ] Libérer la mémoire des utilisateurs inactifs
- [ ] Tester sur staging, puis livrer

## 5. Notifications Supabase (Realtime)
- [ ] Liste centrale des tables surveillées, règle écrite dans le dépôt
- [ ] Brancher les notifications sur les tables des groupes A, B et C
- [ ] Reconnexion : rechargement complet en arrière plan quand la connexion revient
- [ ] Rechargement manuel possible
- [ ] Vérifier que chaque copie du serveur reçoit les notifications
- [ ] Tester : modifier une ligne directement dans Supabase, le serveur la voit sans relecture au message

## 6. Ce qui dépend du message (groupe D)
Précision de Bourama le 02/12 : le choix des comportements pertinents (petit modèle) est DÉSACTIVÉ, il n'existe plus en pratique, il sort du chantier et ne doit pas être traité. Ce que le code montre encore au commit e54edb2 : l'appel `choisir_comportements_pertinents` est toujours écrit dans `core/main.py`, mais il ne fait aucun appel de modèle quand il n'y a aucun candidat (procédures et comportements de la configuration). À confirmer en mesurant avec les temps par étape (ligne `choix_comportements`).
- [x] Choix des comportements pertinents : désactivé, hors chantier
- [ ] Notions pertinentes et signalements : sortis du chemin de la question si possible, sinon prouver que l'attente est nécessaire
- [ ] Lecture des liens du message : seulement s'il y en a, sans rien ajouter sinon
- [ ] Modération d'entrée : confirmer qu'elle reste parallèle et n'attend que devant la révélation

## 7. Vérification finale
- [ ] Mesurer sur production : préparation avant la question sous une seconde (objectif à confirmer avec Bourama)
- [ ] Parcourir le chemin du message : plus aucune attente non justifiée
- [ ] Mettre à jour RESUME.md, MESURES.md et ce fichier
- [ ] Mettre à jour la section de CLAUDE.md avec les nouvelles règles (mémoire par utilisateur, notifications, échauffement)

## 8. Décision de région (non urgente après ce chantier)
- [ ] Bourama tranche : déplacer Supabase vers Francfort, ou le serveur vers la côte ouest des États-Unis, ou rien
