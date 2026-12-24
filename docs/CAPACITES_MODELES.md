# Model capabilities

[English version] · [Français](CAPACITES_MODELES.fr.md)

Each model of the picker has four capabilities stored in the Supabase table `modeles_llm`:

| Column | Meaning |
|---|---|
| `voit_images` | The model reads an image sent to it directly |
| `voit_videos` | The model reads a video sent to it directly |
| `entend_audio` | The model hears an audio sent to it directly |
| `appelle_outils` | The model calls tools |
| `capacites_verifiees_le` | Date of the last verification |

Values: `true` is verified and capable, `false` is verified and not capable, `NULL` is not verified. A model that is not verified is treated as not capable, so nothing changes for it: Gemini reads the media and passes the description, as before.

## Where it lives in the code

- `core/fournisseurs_llm.py` reads the columns with the rest of the model configuration (one-minute cache, never on the path of a message) and keeps them in the `capacites` key of each model.
- `core/capacites_modeles.py` answers `modele_sait(model_id, capability)` and `lecteur_du_media(model_id, media_type)`. The reader is the model itself when it is verified as able to read the media, and Gemini otherwise.
- `scripts/verifier_capacites_modele.py` tests a model for real before it is added and prints the SQL for the migration. `--tous-les-modeles` lists the models that are still not verified.
- Migration: `migrations/2026_12_14_capacites_modeles.sql`.

## Current state

The columns, the reading, the verification script and the image translation of the three native adapters exist (`core/adaptateur_claude.py`, `core/adaptateur_gemini.py`, `core/adaptateur_responses.py` for GPT, Grok and Meta). An adapter sends an image only to a model verified as able to see it (`ClientCompatible.images_permises`); for any other model the image is dropped as before. Accepted images are JPEG, PNG and WebP sent as data URLs, anything else is reported to the model in a short note.

Direct path (`core/main.py`): when the chosen model is verified able to see, it receives the image itself, without going through Gemini (`parties_images_directes`). Gemini stays the reader for unverified models, automatic mode, DeepSeek, video frames, unsupported formats, more than 20 images or more than 3.5 MB in total. `voit_videos` and `entend_audio` have no direct path yet and stay `NULL`.
