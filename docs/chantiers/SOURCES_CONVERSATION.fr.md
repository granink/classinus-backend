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

## Recherche approfondie (19/12/2026)
Retour de Bourama : la recherche approfondie (`tavily_research`) ne suivait pas le même chemin de sources que la recherche web simple.
- Cause, vérifiée sur un vrai résultat enregistré : l'outil ne renvoie pas `{"results": [...]}` comme `tavily_search`, mais `{"content": rapport, "sources": [{url, title, favicon}], ...}`. La détection générique ne trouvait aucune source : pas de puce, et le modèle ne recevait pas les numéros `[[n]]`.
- Correctif (`core/sources_recherche_approfondie.py`, branché dans `core/execution_outils.py`) : la liste `sources` est lue comme n'importe quelle source, numérotée sur toute la conversation par `CompteurSources`, et envoyée dans l'évènement `sources` habituel.
- Les marqueurs propres au rapport (`[1][27]`, la position dans la liste de Tavily) sont réécrits en `[[n]]` avec les numéros de la conversation avant que le modèle ne lise le rapport, pour qu'il cite les bonnes sources. Les `[[n]]` déjà présents, les liens markdown `[x](url)` et les numéros inconnus ne sont pas touchés.
- Tests : `tests/test_sources_recherche_approfondie.py`.
