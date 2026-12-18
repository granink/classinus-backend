> [English version](./API.md) · **Version française**

# API Classinus

## Point d’entrée

L’application FastAPI est créée dans `api/main.py`. Les routes applicatives sont montées sous des routeurs dédiés. Les chemins exacts doivent être vérifiés dans le routeur concerné : ce guide présente les domaines fonctionnels sans recopier une liste de routes qui évolue avec le code.

L’endpoint de santé public est `GET /health`. `GET /health/me` est protégé par l’authentification utilisateur.

## Domaines exposés

| Domaine | Modules principaux |
|---|---|
| Chat et conversations | `api/chat.py`, `api/historique.py`, `api/creations.py` (liste des animations et fiches retrouvées dans l'historique), routes du mode actif, persona et guide |
| Comptes et profils | `api/auth.py`, `api/profiles.py`, `api/agents.py` |
| Fichiers et documents | `api/uploads.py`, `api/lecteurs.py` (conversion des anciens fichiers Office pour les lecteurs, `core/conversion_office.py`), `api/documents_apercu.py` (réécriture d'un passage depuis l'aperçu Word, `core/reecriture_passage.py`), `api/fichiers_r2.py`, `api/fichiers_archive.py`, `api/fichiers_externes.py` |
| Bibliothèques | `api/bibliotheque_utilisateur.py`, `api/bibliotheque_publique.py`, dossiers, commentaires, étoiles et compteurs |
| Mémoire, comportements et skills | `api/memoire_eleve.py`, `api/comportements_etudiants.py`, `api/skills.py` |
| Génération et médias | `api/generation.py`, `api/higgsfield.py`, `api/rendu_animation.py`, aperçu de liens |
| Connexions | `api/connexions.py`, `api/connexions_notion.py`, `api/connexions_github.py` |
| Temps réel et appareils | canal temps réel, canal agent applicatif, Gemini Live et appareils mobiles |
| Notifications et rappels | `api/notifications.py`, `api/notifications_push.py`, minuteurs |
| Retours et modération | feedback, signalements et audits |

La liste exacte des routeurs montés est dans la section d’assemblage de `api/main.py`.

## Serveurs MCP

Les services MCP sont exposés sur des chemins distincts de l’API REST. Leur liste et leur mode d’authentification sont décrits dans [MCP et connecteurs](MCP_ET_CONNECTEURS.md).

## Ajouter ou modifier une route

1. Identifier le domaine fonctionnel et le routeur existant dans `api/`.
2. Placer la logique réutilisable dans `core/` plutôt que de concentrer la logique métier dans le routeur.
3. Appliquer l’authentification adaptée à la route et vérifier l’identité à partir du contexte authentifié.
4. Ajouter ou mettre à jour les tests associés.
5. Si la modification touche le schéma Supabase, ajouter une migration SQL dans `migrations/` et la faire appliquer sur l’environnement ciblé avant de dépendre de cette migration.

## Administration du blog (`/api/admin/blog`)

Lister, lire, créer et modifier des articles, et envoyer une couverture (`POST /api/admin/blog/images`). Deux façons d'entrer :

- la connexion d'un compte dont `profiles.role` vaut `admin` (la page `/admin/blog`) ;
- une clé de service envoyée dans l'en-tête `X-Blog-Cle`, comparée à la variable d'environnement `BLOG_CLE_SERVICE`, pour qu'un script ou un outil connecté publie sans session. Sans variable posée, la clé est refusée. Elle n'ouvre que ces routes du blog.

## Contexte ajouté depuis la barre de saisie (`contexte_ajoute`)

Depuis le 6 décembre 2026, le message du chat (`POST /api/chat`) accepte une liste facultative `contexte_ajoute` : les éléments choisis par la personne avec le panneau « / » de la barre de saisie (un skill, un fichier de la bibliothèque, un connecteur, une ressource d'un connecteur). Depuis le 7 décembre 2026 ils valent pour toute la conversation, comme une mention constante : le navigateur renvoie la liste avec chaque message tant que la personne ne retire pas un élément, et le serveur ne garde rien. Seuls des identifiants et des noms affichés voyagent.

- `core/contexte_ajoute.py` transforme la liste en un court bloc de consignes ajouté au prompt système, comme la localisation. Il ne lit rien en base et n'appelle aucun réseau : le chat n'attend jamais après lui. Les outils habituels (`gerer_skill`, `gerer_document_bibliotheque`, la lecture des ressources d'un connecteur) vérifient que chaque élément appartient bien à la personne, donc un identifiant inventé ne donne accès à rien.
- Le bloc demande au modèle de lire un skill, un fichier ou une ressource seulement s'il ne l'a pas déjà lu dans la conversation, et de continuer à s'en servir tant qu'il est listé.
- Plafonds : 20 éléments par message, 120 caractères par nom, 2048 par adresse de ressource.
- `GET /api/mcp-personnalises/{serveur_id}/ressource?uri=…` rend le texte d'une ressource, pour l'ouvrir dans le lecteur à côté du chat.
- `GET /api/mcp-personnalises/{serveur_id}/ressources` liste les ressources d'un connecteur pour ce panneau. Elle n'est appelée que lorsque la personne ouvre ce connecteur dans le panneau.
- `GET /api/mcp-personnalises/{serveur_id}/prompts` et `GET /api/applications/{nom}/prompts` (11 décembre 2026) listent les modèles de consigne (prompts MCP) que déclare un connecteur personnalisé ou une de nos applications, pour l'onglet Prompts. Même règle : appelées seulement quand l'onglet est affiché. Un serveur qui ne déclare aucun prompt répond par une liste vide. Un prompt ajouté au contexte est un élément `prompt` (`id` est le nom du prompt, `serveur_id` le connecteur) : le bloc dit au modèle de le demander avec `obtenir_prompt` à ce connecteur. Pour nos applications, `lister_prompts` et `obtenir_prompt` ne sont donnés au modèle que si le serveur de l'application déclare des prompts. Un clic sur un prompt l'ouvre dans le lecteur : `GET /api/mcp-personnalises/{serveur_id}/prompt?nom=...` et `GET /api/applications/{nom}/prompt?prompt=...` (12 décembre 2026) répondent `{texte, description, arguments}`. `texte` est ce que le serveur donne sans aucune valeur (Markdown) ; un prompt à arguments obligatoires répond `texte: null`, car son texte dépend des valeurs, et l'interface montre alors sa description et ses arguments.
- L'article du guide de la conversation (table `documents`, `1.6-classinus-utiliser-la-conversation.md`) reçoit sa section 9 par `migrations/2026_12_06_guide_panneaux_contexte_chat.sql`, à appliquer à la fusion de la branche.
