# Sources du chat numérotées sur toute la conversation

[English version](SOURCES_CONVERSATION.md) · **Version française**

Décision de Bourama du 05/12/2026 : l'IA doit pouvoir citer de nouveau, dans un message ultérieur, les sources trouvées dans un message précédent.

## Le problème
La numérotation repartait à 1 à chaque message et les sources n'étaient connues que du message qui avait lancé la recherche. Un marqueur `[[3]]` dans un message ultérieur ne renvoyait donc à rien.

## Ce qui a été fait
- Le compteur continue après le plus grand numéro déjà donné dans la conversation (`CompteurSources` dans `core/sources_conversation.py`).
- Une source déjà vue (même adresse et même repère) garde son numéro au lieu d'en recevoir un nouveau. Deux pages d'un même livre sont deux sources.
- Le modèle reçoit à la fin du message système le bloc `<sources_precedentes>` : « numéro : titre » des 40 sources les plus récentes, pour les citer de nouveau avec `[[n]]` sans relancer de recherche.
- La consigne `<citations_sources>` (`core/profils_agents.py`) dit aussi où placer le marqueur : toutes les sources regroupées à la fin du paragraphe (ou de la suite de paragraphes tirés des mêmes sources), jamais dans un titre ni un bloc de code.

## Lecture des sources et règle « le chat n'attend rien »
- La lecture se fait côté base, par la fonction SQL `sources_de_conversation(p_user_id, p_conversation_id)` (migration `migrations/2026_12_05_sources_de_conversation.sql`). Elle ne rapatrie pas les résultats complets des outils et filtre sur l'utilisateur.
- Elle est lancée en arrière-plan dès l'arrivée du message (`precharger`, appelé au début de `chat()` dans `core/main.py`). La boucle de l'agent n'attend au plus que 1 seconde (`DELAI_ATTENTE_SECONDES`) ; au-delà, ou en cas d'erreur, la réponse part sans la liste et la numérotation repart comme avant.
- Aucune lecture pour le tout premier message d'une conversation.

## Conversations anciennes
Avant le 05/12, les numéros se répétaient d'un message à l'autre. Dans ce cas le numéro désigne la source du message le plus récent qui l'a utilisé ; chaque puce retrouve d'abord les sources de son propre message.

## Tests
`tests/test_sources_conversation.py`.
