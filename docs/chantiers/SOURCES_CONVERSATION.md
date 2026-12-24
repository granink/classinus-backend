# Chat sources numbered across the whole conversation

**English version** · [Version française](SOURCES_CONVERSATION.fr.md)

Bourama's decision of 05/12/2026: the AI must be able to cite again, in a later message, the sources found in an earlier message.

## The problem
Numbering restarted at 1 in every message and sources were only known to the message that ran the search. A `[[3]]` marker in a later message therefore pointed to nothing.

## What was done
- The counter continues after the highest number already given in the conversation (`CompteurSources` in `core/sources_conversation.py`).
- A source already seen (same address and same locator) keeps its number instead of getting a new one. Two pages of the same book are two sources.
- The model receives a `<sources_precedentes>` block at the end of the system message: "number: title" for the 40 most recent sources, so it can cite them again with `[[n]]` without searching again.
- The `<citations_sources>` instruction (`core/profils_agents.py`) also says where to place the marker: all sources grouped at the end of the paragraph (or of consecutive paragraphs drawn from the same sources), never in a heading or code block.

## Reading the sources and the "chat waits for nothing" rule
- Reading happens in the database, through the SQL function `sources_de_conversation(p_user_id, p_conversation_id)` (migration `migrations/2026_12_05_sources_de_conversation.sql`). It does not bring back full tool results and filters on the user.
- It starts in the background as soon as the message arrives (`precharger`, called at the start of `chat()` in `core/main.py`). The agent loop waits at most 1 second (`DELAI_ATTENTE_SECONDES`); beyond that, or on error, the answer goes out without the list and numbering restarts as before.
- No read for the very first message of a conversation.

## Older conversations
Before 05/12, numbers repeated from one message to the next. In that case a number means the source of the most recent message that used it; each chip first looks up the sources of its own message.

## Tests
`tests/test_sources_conversation.py`.

## Deep research (19/12/2026)
Bourama's report: deep research (`tavily_research`) did not follow the same source path as the simple web search.
- Cause, checked on a real saved result: the tool does not return `{"results": [...]}` like `tavily_search`, but `{"content": report, "sources": [{url, title, favicon}], ...}`. The generic detection found no source, so no chip was shown and the model never received the `[[n]]` numbers.
- Fix (`core/sources_recherche_approfondie.py`, wired in `core/execution_outils.py`): the `sources` list is read like any other source, numbered across the conversation by `CompteurSources`, and sent as the usual `sources` event.
- The report's own markers (`[1][27]`, the position in Tavily's list) are rewritten to `[[n]]` with the conversation numbers before the model sees the report, so it cites the right sources. Existing `[[n]]`, markdown links `[x](url)` and unknown numbers are left untouched.
- Tests: `tests/test_sources_recherche_approfondie.py`.
