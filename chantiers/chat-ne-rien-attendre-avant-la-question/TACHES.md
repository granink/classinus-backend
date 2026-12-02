# Tâches du chantier : le chat ne doit rien attendre avant la question

Dernière mise à jour : 2026-12-02 (groupe A codé et testé en local, voir ci-dessous). Cocher une case seulement quand c'est fait ET vérifié (en staging pour le code). Ordre proposé à Bourama, en attente de sa validation.

## 0. Préparation
- [x] Diagnostic dans les journaux de production (serveur Francfort, Supabase Californie)
- [x] Chantier créé dans le dépôt (RESUME.md, MESURES.md)
- [x] Étape 1 : liste de tout ce que le chat lit avant la question (LISTE_LECTURES.md)
- [ ] Bourama valide l'ordre de travail (groupes A et C d'abord, puis B)
- [ ] Vérifier le coût de `choisir_comportements_pertinents` (appel de modèle ou non)
- [ ] Vérifier la source de `obtenir_sections_guide` et `obtenir_etat_editeur`
- [ ] Faire l'inventaire des invalidations de cache déjà existantes (ex. comportements reçus)
- [ ] Vérifier les limites du plan Supabase pour les notifications en direct (connexions, messages)
- [ ] Ajouter des temps par étape dans les journaux (avant toute modification, pour mesurer le gain)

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
- [ ] Mode actif, persona pédagogique, guide actif, mode source : chargés à l'ouverture de la conversation, mis à jour par le clic qui les change
- [ ] Outils retenus au tour précédent : gardés en mémoire, mis à jour à la fin de chaque tour (en arrière plan)
- [ ] Plus aucune relecture bloquante à l'expiration d'un cache
- [ ] Tester sur staging, comparer les temps avant et après
- [ ] Livrer en production

## 3. Appel d'échauffement à l'ouverture de l'appli
- [ ] Route backend d'échauffement par utilisateur (charge tout ce qui le concerne, ne bloque rien)
- [ ] Frontend : l'appeler dès que l'utilisateur ouvre l'appli (web, PC, mobile natif, les trois versions)
- [ ] Cas du message envoyé avant la fin de l'échauffement : la question part avec ce qui est prêt
- [ ] Cas du redémarrage du serveur : mémoire vide, question non bloquée
- [ ] Tester sur staging, puis livrer

## 4. Groupe B : propre à la personne (précautions maximales)
- [ ] Mémoire strictement rangée par identifiant d'utilisateur, avec un test qui prouve qu'une personne ne voit jamais les données d'une autre
- [ ] Palier de déblocage des modèles
- [ ] Skills de la personne, préférence "ne plus proposer", mises à jour de skills publics
- [ ] Connexions et MCP personnalisés
- [ ] Comportements de l'étudiant et comportements reçus par code
- [ ] Code actif et rattachements de l'élève
- [ ] Sommaire de la mémoire (prévenir à chaque écriture)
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
