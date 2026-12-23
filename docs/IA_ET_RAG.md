# AI providers and document retrieval

[English version] · [Français](IA_ET_RAG.fr.md)

## Chat orchestration

`core/main.py` exposes the entry point for the conversation engine. Orchestration uses specialized modules for prompt construction, history, tool routing, model calls, and persistence.

**Action budget per answer**: a turn starts with 5 tool round trips and gains 5 more each time it runs out, as long as no identical call is repeated 3 times in a row, up to an absolute cap. That cap is the `plafond_absolu` row of the Supabase table `parametres_outils` (100 since 2026-12-21; the code falls back to 20 if the table cannot be read), cached for 24 hours. When it is reached, the model writes a final answer and the "Continue" button resumes the work. The tool results of a message that go back to the model are capped by `CLASSINUS_CHAT_MAX_OUTILS_PAR_MESSAGE` (100 by default): above it the server keeps the most recent ones. Keep both values together, otherwise a long turn loses its oldest results at the next message.

**Loop detection and the pre-limit warning**: the code lives in `core/detection_boucle_outils.py`. Three identical calls in a row stop the turn before the third runs (same as before). A cycle without progress (the same 2 or 3 different calls coming back 3 times in a row, each time with the same results) never stops the work: the model only receives one reminder to change approach or conclude. A poll whose results change is never flagged. About 5 actions before the absolute cap (`CLASSINUS_AVERTISSEMENT_AVANT_PLAFOND`, 0 turns it off) the model is warned once so that it finishes cleanly. These reminders start with "Point d'étape : " and are never replayed when the "Continue" or "Retry" button resumes the work. There is deliberately no token or cost cap on a turn: it could cut legitimate work, and prompt caching already keeps long turns cheap.

The default chat path and premium providers are separate paths. Details are in `core/main.py`, `core/fournisseurs_llm.py`, and the related adapters.

## Providers

The repository contains adapters for several provider families, including Groq, Google Gemini, Anthropic Claude, OpenAI, xAI/Grok, DeepSeek, and Meta. A provider is available only when its configuration and credentials are present and access is authorized.

Model IDs and display labels can be configured in Supabase. Catalogues and versions change, so do not hard-code a model list in this documentation as if it were permanent.

Core variables found in the repository:

- `GROQ_API_KEY`
- `GOOGLE_API_KEY`

Additional providers use their own variables. See [`RAILWAY_DEPLOY.md`](./deployment/RAILWAY_DEPLOY.md) for the current operational list.

**Reasoning effort (every model, no exception)**: each model of the picker has its effort levels in `core/efforts_modeles.py`, taken from the documentation of its provider (checked 2026-11-13), and the adapter sends the chosen level to the API (`reasoning_effort`). When nothing valid is requested, the lightest level the model accepts is sent, so a model that thinks by default (GLM 5.3 defaults to its maximum level, Muse Spark Open to `xhigh`) never thinks at full depth by accident. A test (`tests/test_adaptateurs_llm.py`, `test_aucun_modele_du_catalogue_sans_effort_branche`) fails when a catalogue model has no effort wiring. The rule is in `CLAUDE.md`. Since 2026-11-22 the chosen level is also sent on the text-only path (`generer_reponse_premium` in `core/fournisseurs_llm.py`, used when a model cannot receive its tools), for every provider and not only DeepSeek, and DeepSeek V4.1 Flash routed through Vultr receives the level as chosen, `max` included: it is never replaced silently. If Vultr refuses a level (error 400 or 422 that mentions the effort), the call goes to the usual route (Baseten or DeepSeek direct) with the same level, without sidelining Vultr; with no other route, the error is shown rather than the level being changed. Tests: `tests/test_effort_texte_seul.py` and `tests/test_vultr_deepseek.py`.

**Model configuration read (2026-12-01)**: `core/fournisseurs_llm.py` keeps the model configuration in a cache of about one minute. A refresh used to take 13 Supabase reads one after the other (about 200 ms each, nearly 3 seconds paid by the chat turn that found the cache expired), and simultaneous calls could each repeat the whole series. It now takes 5 reads (`fournisseurs_llm` and `modeles_llm` with `select("*")`, `textes_modeles_llm`, `acces_anticipe_modeles`, `deblocages_modeles`), and a single refresh runs in the background: once the configuration is known, a chat message never waits for it (it gets the previous value at once, as required by the rule in `CLAUDE.md`); only the very first start waits. A column that a migration has not created yet is simply missing from the row and read with `.get()`, so nothing breaks: switches off, direct route. Tests: `tests/test_config_modeles_lectures.py`.

## Prompt caching and token metering

Every tool step resends the whole context (system prompt, tools, history, tool results) to the model, so input is the dominant cost. Providers only reuse from their cache the **identical beginning** of a request, billed much lower. The first byte that changes makes everything after it billable again.

**Prompt layout** (`core/construction_system_prompt.py`, assembled in `core/main.py`):

1. first system message: the **stable** part (platform, agent page, skills, connections, configuration, memory, modes);
2. the conversation history;
3. second system message: the **variable** part (blocks that depend on the message or the screen, date and time, tool journal, progress note);
4. the current question.

Any new prompt block that changes from one message to the next goes **after** `MARQUEUR_PARTIE_VARIABLE`, never before.

**Per-provider cache**:

| Provider | Mechanism |
|---|---|
| Claude | `cache_control` markers set by `core/adaptateur_claude.py` (last tool, system, end of history, last message). `CLAUDE_CACHE_PROMPT=0` turns it off, `CLAUDE_CACHE_TTL=1h` extends the lifetime (default 5 min) |
| GPT, Grok | automatic cache; a stable `prompt_cache_key` is sent by `core/adaptateur_responses.py`. `CACHE_PROMPT_CLE=0` turns it off |
| Meta, Gemini, DeepSeek, GLM, Qwen, NVIDIA | provider-side automatic cache, nothing to send: only a stable beginning matters |

To keep the start of the request identical from one message to the next (all providers): the "MODE COURS" block sits in the variable part of the prompt, and tools forced by context (attached media or document, trimmed history, live channel, active code) are no longer in the tool list: their description is appended to the end of the prompt and the model calls them through `appeler_outil`. Tools picked with the Tools button and tools present on almost every message (`OUTILS_FORCES_CONSTANTS` in `core/routage_outils.py`) stay in the list.

**Metering** (`core/usage_llm.py`): one `[USAGE]` line per call in the application logs: `entree` (input), `cache_lu` (cache read), `cache_ecrit` (cache written), `sortie` (output), `part_cache`, message and tool counts, and three fingerprints (`empreinte_outils`, `empreinte_tete`, `empreinte_debut_historique`). If the fingerprints stay the same between calls but `cache_lu` stays at 0, the cause is on the provider side; if they change, the beginning of our request is moving. Forced-conclusion and re-read calls are not metered yet.

**Tools obtained with `demander_outils`**: the tool list sent to the provider no longer changes during a turn. It comes before the system prompt and the history, so extending it made everything re-read at full price (a third of the tokens not read from cache in the production logs of 2026-11-08). Found tools arrive as a **sheet** (name, role, parameters) in the `demander_outils` result, and the model calls them through the fixed `appeler_outil(nom, arguments)` tool. The server unwraps the call before running it (`deballer_appels_appeler_outil`, in `core/routage_outils.py`): chat cards, approvals, limits, journal and repetition detection only see the real tool. An unknown name or a missing required argument sends the reason back to the model. The tools the turn started with are still called directly, and `garder_outils` keeps an obtained tool for the next message, where it becomes direct. The `garder_outils` definition is fixed (no more `enum` of names): its names are checked server-side by `_valider_noms_a_garder`.

**Tool result journal** (`core/historique_outils.py`, `cache-prompt-cout-entree` workstream, phase 1): results from earlier turns form a journal placed in the variable part. Nothing is cut on arrival; only old results are replaced by a one line reminder (tool name, size, start of the call arguments), the full result staying archived and retrievable with `rappeler_resultat_outil`. A single sentence at the top of the journal explains the reminders. The computation works **in steps**: the history is replayed message by message, and when the volume exceeds the high threshold it drops at once to the low threshold; a replaced result stays replaced, so the journal no longer slides with every new result. Never replaced: the last message that carries tools (work in progress, within a 60,000 character cap, see below), the latest results as long as they fit within the high threshold, and the most recent skill and memory reads. Settings (environment variables, default in parentheses):

| Variable | Role |
|---|---|
| `CLASSINUS_CHAT_JOURNAL_OUTILS_PALIERS` (1) | `0` restores the old single sliding threshold (rollback) |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_SEUIL_HAUT` (`SEUIL_CARACTERES_OUTILS_HISTORIQUE`, 12000) | volume above which the oldest results are replaced |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_SEUIL_BAS` (two thirds of the high threshold) | volume it drops to at once |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_DERNIERS_ENTIERS` (3) | latest results kept whole, within the high threshold |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_PROTEGES` (`gerer_skill,memoire_sommaire,memoire_lire`) | tools never replaced while among the most recent |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_PROTEGES_MAX` (2) | number of protected results kept whole (0: unbounded) |
| `CLASSINUS_CHAT_JOURNAL_OUTILS_DERNIER_MESSAGE_PLAFOND` (60000) | maximum volume kept whole in the last message that carries tools, most recent first; older results of that message become reminders (0: no cap, all of it, rollback) |
| `CLASSINUS_CHAT_RAPPEL_OUTIL_ARGUMENTS` (80), `CLASSINUS_CHAT_RAPPEL_OUTIL_APERCU` (0) | size of the arguments and of the result start shown in a reminder |

The journal sits after the history: while it stays there the steps bring no cache gain, only a steadier and shorter journal. On three real agent conversations (15 tool calls per message on average), the mean journal size is 4 to 13% above the old computation without the cap on the last message, and 7 to 20% below it with the 60,000 character cap, which is on by default since 2026-12-02. Figures are in characters, not billed tokens. To watch after activation: the rate of repeated `rappeler_resultat_outil` calls (3.1% before).

## Tools

Tools are registered and filtered by registry and permission modules, especially `core/registre_outils.py`, `core/mcp_tools.py`, and specialized execution modules. Some calls require explicit approval and server-side safeguards.

## Rich display blocks

Besides tools, the model can answer with fenced display blocks that the frontend renders as cards. They are output formats, not tools: nothing is executed server-side. Their instructions live in `INSTRUCTIONS_FORMATS_AFFICHAGE` (`core/profils_agents.py`) and are covered by `tests/test_affichages_riches_prompt.py`.

- `meteo`: weather of a place, current conditions and daily forecast.
- `produits`: side-by-side comparison of two to four products.
- `etapes`: numbered how-to steps.
- `suivi`: two to four follow-up questions shown under the answer as clickable suggestions (see below).

Figures, prices and links in these blocks must come from a tool or a search, never from the model's memory.

The `recette` (recipe) and `itineraire` (itinerary) blocks are no longer described to the model (removed on 2026-12-16 to free system prompt space), but the frontend still renders them so that messages already generated keep displaying.

### Follow-up questions (`suivi`)

Added on 2026-12-05. The model writes the `suivi` block itself, as the very last thing of its answer, in the same stream: there is no second model call, so nothing waits before or after the answer. The instruction (in `INSTRUCTIONS_FORMATS_AFFICHAGE`) asks for two to four short questions in the language of the conversation, never more than one block per answer, and tells the model when to leave it out (greeting, very short answer, error, tool failure, or when it is waiting for the user's reply). The frontend shows the questions only under the last answer of a finished turn; a click puts the question in the input box without sending it. Covered by `tests/test_suivi_questions_prompt.py`. The Thonny client never receives this instruction. The frontend side is described in `docs/AFFICHAGES_RICHES.md` of `classinus-frontend`.

## Embeddings and RAG

Two vector-search use cases are distinct:

- `core/retriever.py`: retrieves indexed content used by the AI engine.
- `core/bibliotheque_rag.py`: searches the user's personal file library.

Vectorization and text chunking are shared through `core/embeddings.py`. SQL migrations and related RPC functions are part of the Supabase contract.

## Indexing

Processing and indexing tools are mainly in `indexers/`, `core/`, and `scripts/`. Before adding an indexer, identify its target storage, corresponding vector-search function, and document access rules.
