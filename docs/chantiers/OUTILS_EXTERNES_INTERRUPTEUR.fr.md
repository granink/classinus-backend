# Interrupteur d'exposition externe des outils

[English version](OUTILS_EXTERNES_INTERRUPTEUR.md) · **Version française**

Ajouté le 2 décembre 2026 à la demande de Bourama. Un outil s'écrit **une seule fois**, pour Classinus. Pour qu'un client externe (par exemple Claude, par le serveur MCP `/mcp/espace`) puisse l'utiliser, il suffit de passer son interrupteur à « exposé ». Rien n'est réécrit, ni pour les outils déjà là, ni pour les nouveaux.

## Comment ça marche

- Le serveur interne `mcp_generation` reste la seule source des outils.
- Au démarrage, `core/exposition_externe.py` analyse chaque outil interne et décide s'il **peut** être exposé.
- Pour chaque outil exposé, une enveloppe fine est enregistrée sur le serveur externe `mcp_espace`, sous le nom `clovis_<nom>`, avec le même schéma, la même description et le même code.
- La seule différence entre les deux serveurs est la façon de savoir **qui** appelle. En interne, l'identité vient de la requête locale. En externe, elle vient **uniquement du jeton déjà vérifié**. L'enveloppe donne à l'outil un contexte où `user_id` est celui du jeton et `agent_id` vaut `clovis`. Rien de ce que l'appelant envoie ne peut changer cela.
- L'interrupteur agit à chaud : le serveur relit la table au plus toutes les 30 secondes, sans redéploiement.

## Tout est fermé par défaut

- Pas de ligne dans la table `outils_exposition_externe` = outil fermé. Un nouvel outil est donc fermé tant qu'on ne l'ouvre pas.
- Si la table est illisible (panne, table pas encore créée), rien n'est exposé et l'erreur est journalisée.
- Les outils écrits à la main dans `core/serveur_mcp_espace.py` ne sont jamais touchés. Si un nom `clovis_<nom>` existe déjà là-bas, il garde la priorité (raison `NOM_DEJA_PRIS`).

## Ce qui ne peut pas être ouvert

| Raison | Sens |
| --- | --- |
| `CHAT_SEULEMENT` | Décision déjà prise : minuteurs, mémoire de l'élève, changement de mode. |
| `APPAREIL_A_DECIDER` | Outils du canal en direct (écran, application, PC, téléphone). Fermés tant qu'une décision explicite ne les autorise pas. |
| `LIE_A_UNE_CONVERSATION` | L'outil agit sur la conversation en cours, qui n'existe pas côté externe. Détecté automatiquement. |
| `CONTEXTE_INCONNU` | L'outil lit une information que le serveur externe ne fournit pas. Détecté automatiquement. |
| `NOM_DEJA_PRIS` | Un outil externe écrit à la main porte déjà ce nom. |
| `SOURCE_ILLISIBLE` | Le code n'a pas pu être analysé, fermé par sécurité. |

## Ouvrir ou fermer un outil

Routes réservées aux administrateurs (`profiles.role = 'admin'`), base du futur bouton de l'interface :

- `GET /api/admin/outils-externes` : tous les outils internes, avec `exposable`, `expose` et la raison du blocage en français et en anglais.
- `PUT /api/admin/outils-externes/{nom_outil}` avec `{"expose": true}` ou `{"expose": false}`. Ouvrir un outil non exposable est refusé (409). Fermer est toujours permis.

Sans passer par l'API : `update public.outils_exposition_externe set expose = false;` ferme tout d'un coup.

## Ajouter un nouvel outil

1. Écrire l'outil dans le serveur interne, comme avant (`@mcp_generation.tool()`).
2. C'est tout pour le code. L'outil est fermé en externe.
3. Pour l'ouvrir : le bouton (ou la route `PUT`) ci-dessus. Aucun déploiement, aucune migration.

Un outil qui lit `conversation_id` ou toute information de contexte autre que `user_id` et `agent_id` ne pourra pas être ouvert : c'est volontaire.

## Table `outils_exposition_externe`

Migration : `migrations/2026_12_02_outils_exposition_externe.sql`, à appliquer **après** le déploiement du code. Sécurité par ligne activée et aucune règle : seul le backend lit et écrit.

| Colonne | Rôle |
| --- | --- |
| `nom_outil` | Nom de l'outil interne. Clé primaire. |
| `expose` | Interrupteur. |
| `modifie_par` | L'administrateur qui a basculé l'interrupteur. `ON DELETE SET NULL`. |
| `updated_at` | Dernière modification. |

La table est séparée de `registre_outils_plateforme` à dessein : l'insertion dans cette dernière déclenche une notification « nouvel outil » aux utilisateurs. Elle ne contient aucune donnée d'utilisateur ordinaire, donc aucune entrée dans la purge de compte ni dans l'export. Le seul identifiant de personne est celui d'un administrateur, remis à vide à la suppression de son compte.

## Annotations envoyées aux clients externes

- Outil dans `OUTILS_SENSIBLES` : `destructive_hint = true`.
- Nom qui commence par un verbe de lecture (`lire`, `consulter`, `chercher`, `rechercher`, `lister`) et non sensible : `read_only_hint = true`.
- Tout le reste : `read_only_hint = false`, et **rien n'est affirmé** sur le caractère destructif, pour que le client suppose le pire. Certains outils `gerer_*` savent supprimer selon l'action demandée.

## Tests

`tests/test_exposition_externe.py` : tout fermé par défaut, panne de la base, ouverture et fermeture à chaud, même schéma que l'outil interne, identité tirée du jeton et jamais de l'appelant, outils non exposables, priorité des outils écrits à la main. Sans réseau.
