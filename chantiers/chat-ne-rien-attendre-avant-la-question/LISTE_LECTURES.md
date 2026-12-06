# Étape 1 : tout ce que le chat lit avant d'envoyer la question

Établi le 02/12/2026 en lisant le code au commit b54e957 (api/chat.py, core/main.py, core/construction_system_prompt.py et les fonctions appelées). Ce n'est pas mesuré lecture par lecture : les coûts viennent des journaux de production du 01/12, les durées de cache viennent du code. Environ trente lectures distinctes sur le chemin d'un message (la "quarantaine" annoncée avant était une estimation).

## Ordre réel d'un message
1. `api/chat.py` `_resoudre_modele_force` : lit `agents.distributeur_debloque` puis `deblocages_paliers` (palier de la personne). Aucun cache. Bloque avant même que le chat démarre.
2. `core/main.py` `chat()`, modération d'entrée lancée en parallèle (appel de modèle, porte de sécurité, attendue seulement avant de révéler du contenu : légitime).
3. Vague 1 en parallèle : mode actif de la conversation (cache 5 min), comportements de l'étudiant (cache 2 min, 4 tables), persona pédagogique (cache 5 min), guide actif (cache 5 min), mode source (cache 5 min), sommaire de la mémoire (aucun cache), catalogue des skills (skills de la personne, skills officiels, préférence "ne plus proposer", mises à jour de skills publics : peu ou pas de cache), connexions (états des connexions + MCP personnalisés).
4. Vague 2 en parallèle, après la vague 1 : notions pertinentes (recherche sémantique sur le message), comportements reçus par code (cache 2 min), code actif de l'élève (rattachements_codes). Puis signalements pertinents (si code actif). Puis choix des comportements pertinents.
5. `outils_retenus_conversation` (aucun cache), lu seul.
6. Le routeur d'outils automatique est DÉSACTIVÉ (`ROUTEUR_OUTILS_AUTO_DESACTIVE = True` dans core/constantes_agent.py). Le chemin "prompt optimiste en parallèle" n'est donc pas utilisé : la découverte des outils (cache 24 h par serveur) puis la construction de la consigne se font l'une après l'autre.
7. Construction de la consigne : page Notion de l'agent (cache 24 h, rechargée de Notion en bloquant au premier message après expiration), sections du guide, état de l'éditeur.
8. Enrichissement des liens du message (réseau, seulement s'il y a des liens), puis sauvegarde de la question (déjà en arrière plan), puis appel du modèle (configuration des modèles : déjà en arrière plan).

## Classement

### A. Commun à tous, ne change presque jamais : à garder en mémoire du serveur
- Consigne de base de l'agent (page Notion), cache 24 h mais rechargement bloquant à l'expiration. À passer en rafraîchissement en arrière plan (règle de CLAUDE.md).
- Réglage de l'agent `distributeur_debloque` (table agents), lu à chaque message sans cache.
- Skills officiels (table skills), cache court.
- Outils des serveurs MCP de la plateforme (cache 24 h, même remarque que la consigne : rafraîchir en arrière plan).
- Nom de l'agent : déjà en cache. Configuration des modèles : déjà en arrière plan.
- Lecture de `routeur_outils_auto` dans main.py : chemin mort tant que le routeur est désactivé, à retirer ou à ignorer.

### B. Propre à la personne, change rarement : à charger à l'ouverture de l'appli
- Palier de la personne (deblocages_paliers), sans cache. Il ne dépend pas du message : il doit être chargé à l'ouverture de l'appli et gardé en mémoire par identifiant d'utilisateur, jamais relu à chaque message.
- Skills de la personne, préférence "ne plus proposer les officiels", mises à jour de skills publics.
- Connexions et MCP personnalisés (bloc des connexions).
- Comportements de l'étudiant et comportements reçus par code (cache 2 min : à l'expiration, relecture bloquante).
- Code actif et rattachements de l'élève.
- Sommaire de la mémoire (change quand le modèle écrit en mémoire : prévenir à chaque écriture).

### C. Propre à la conversation, change par un clic : à charger à l'ouverture de la conversation
- Mode actif, persona pédagogique, guide actif, mode source (caches de 5 min, relecture bloquante à l'expiration).
- Outils retenus au tour précédent (sans cache).

### D. Dépend du message : ne peut pas être préparé d'avance
- Modération d'entrée (sécurité, parallèle, légitime).
- Notions pertinentes (calcul sur le message), signalements pertinents.
- Choix des comportements pertinents : DÉSACTIVÉ (précision de Bourama le 02/12), hors chantier.
- Enrichissement des liens du message.

## À vérifier avant de coder
- Le coût réel du choix des comportements pertinents (`choisir_comportements_pertinents`).
- La source de `obtenir_sections_guide` et `obtenir_etat_editeur`.
- Quelles tables sont déjà surveillées ou invalidées (certains caches ont déjà une invalidation, par exemple pour les comportements reçus).
- Les durées de cache existantes (2 à 5 min) donnent des relectures bloquantes régulières : le premier message de chaque session et celui qui suit chaque expiration sont les plus lents.
