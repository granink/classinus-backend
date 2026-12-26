# Model ranking by group and plans

[English version] · [Français](CLASSEMENT_MODELES_PAR_GROUPE.fr.md)

Decided by Bourama on 16 December 2026. A model no longer has a plan name: it is ranked **only by its group**. The plans are **Free, Pro, Max and Ultra**, and nothing else carries those names.

## Why

Before, each model carried three labels that said the same thing: a plan (essentiel, pro, premium, max, ultra), a level (1 to 5) and a group (1 to 5). The words pro, max and ultra were also the names of the plans on the Plans page, so "a Pro model" meant nothing reliable. Premium was not even a plan.

## Model groups

| Group | Displayed name | Examples |
| --- | --- | --- |
| 1 | Elite | Claude Fable 5.2, GPT-6.3 Astra, Gemini 4 Carbon, Muse Wonder |
| 2 | Powerful | Claude Opus 5.6, GPT-6.2 Sol, Gemini 4 Neon, Grok 4.7, DeepSeek V4 Pro, Mistral 5 Flash, Nemotron 3 Ultra |
| 3 | Advanced | Claude Sonnet 5.6, GPT-6.1 Terra, Grok 4.3, Muse Spark 1.3, Mistral 5 Nano, Gemini Helium, Nemotron 3.5 Super VL |
| 4 | Standard | Claude Haiku 5.5, GPT-6 Luna, Gemini 4 Hydrogen, DeepSeek V4.1 Flash, GLM 5.3, Qwen 3.8 27B, Muse Spark Open, Grok Build 0.1, Mistral Large 4, Nemotron 3.5 Lightning |
| 5 | Basic | GLM 5.3 Flash, Qwen 3.8 Flash Next, Muse Glimmer 30B, Nemotron Nano Omni 30B, Free Models Router |

The displayed names live in `textes_modeles_llm` (keys `puissance_groupe_<n>`). A provider has **only one model per group**: the database enforces it (`modeles_llm_distributeur_groupe_key`). The filter panel ("Filter by power") uses these groups.

Note (20 December 2026): Gemini 4 Argon is withdrawn (Google no longer offers it, hidden with `actif = false`). Mistral 5 Flash, Mistral 5 Nano and Mistral Large 4 are served only by OpenRouter (`openrouter_seul`); their effort levels come from the OpenRouter catalogue, with a cautious fallback list in `core/efforts_modeles.py`. Their capabilities (`voit_images`, `appelle_outils`, ...) stay `NULL` until `scripts/verifier_capacites_modele.py` is run where the API keys exist.

## Plans

Table `abonnements`: `cle`, `ordre`, `groupe_max`, `actif`. `groupe_max` is the most powerful group the plan opens; it also opens every lighter group (a lighter group has a bigger number).

| Plan | Opens groups |
| --- | --- |
| Free | 5 |
| Pro | 2, 3, 4, 5 |
| Max | 1, 2, 3, 4, 5 |
| Ultra | 1, 2, 3, 4, 5 |

On top of group 5, the Free plan uses the models unlocked for everyone (table `deblocages_modeles`). As of 26 December 2026 these include DeepSeek V4.1 Flash, GLM 5.3 and Qwen 3.8 27B (group 4).

This is what the Plans page says: Elite from Max, Powerful from Pro. A person with no plan, a visitor or an unknown plan gets the lowest (Free). A person's tier is therefore the key of a plan (`deblocages_paliers.palier`, see [plan unlock](DEBLOCAGE_PALIERS.md)).

## Without touching the code

- **Add a model**: one row in `modeles_llm` with its `groupe` (1 to 5), its provider and its id. No plan or level is needed any more. The provider must not already have a model in that group.
- **Change what a plan opens**: edit `groupe_max` in `abonnements`.
- **Add a plan**: one row in `abonnements`, its displayed name in `textes_modeles_llm` (key `palier_nom_<cle>`, in French and English).
- The server rereads the configuration about every minute.

## Texts of the Plans page

Model names are filled with a marker `{modeles:groupe_<n>}` (for example `{modeles:groupe_1}` for the Elite models), filled by `core/liste_attente.py`. An unknown or empty marker disappears with its parentheses and is never shown raw.

## What changed in the code

- `core/fournisseurs_llm.py`: the configuration is arranged by group (`config["groupes"]`, from the lightest 5 to the most powerful 1) and reads the `abonnements` table (`config["abonnements"]`). API responses no longer send a model's `palier` field: they send `groupe`.
- `core/deblocage_paliers.py`: a tier is a plan. The old names (essentiel, premium, specialise) are refused, and an old row carrying them gives nothing.
- `core/liste_attente.py`: markers by group.
- The `specialise` tier (early access) is gone: early access only goes through `acces_anticipe_modeles`.
- Frontend: a model's type no longer has `palier`.

## Migrations, in this order

1. `migrations/2026_12_16_abonnements_et_groupes.sql`: adds the `abonnements` table, uniqueness per provider and group, and the Free name. Safe for the old server.
2. `migrations/2026_12_16_textes_reperes_par_groupe.sql`: moves the text markers to groups. **After** the new server is deployed.
3. `migrations/2026_12_16_retrait_palier_niveau_modeles.sql`: removes the `palier` and `niveau` columns from `modeles_llm`. Once steps 1 and 2 are checked.
4. `migrations/2026_12_17_textes_mots_du_panneau.sql`: the Plans page names the groups with the panel's words (Elite, Powerful, Advanced, Standard, Basic).

The Staging database is not touched by these migrations: run them on it too when `main` is merged there.

## Tests

`tests/test_deblocage_paliers.py`, `tests/test_modeles_reserve_abonnement.py`, `tests/test_config_modeles_lectures.py`, `tests/test_liste_attente.py` and the other model tests cover groups, plans, reading the `abonnements` table (and its fallback when missing) and the refused old names.
