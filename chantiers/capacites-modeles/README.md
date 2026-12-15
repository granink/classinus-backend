# Worksite: model capabilities

[English version] · [Français](README.fr.md)

Branch: `feat/capacites-modeles` (from `main`). This folder is deleted before the merge, see `CLAUDE.md`.

## Mission (project owner, 14 December 2026)

Some models of the picker cannot see images, cannot see videos, cannot hear audio, or cannot call tools. Others can do all of it or part of it. A media must reach a model that can read it. Today one model (Gemini) reads every image and every video frame.

## Decisions of the project owner

- No manual inventory of models: capabilities are found by an automatic check each time a model is added.
- The check is always done before the model is added.
- Gemini stays as the fallback reader when the chosen model cannot read a media itself.
- When the chosen model can read the media, it receives it directly.

## State

Done and tested (16 tests, `test_capacites_modeles.py`):
- Columns `voit_images`, `voit_videos`, `entend_audio`, `appelle_outils`, `capacites_verifiees_le` in `modeles_llm`. Applied on Classinus Staging (28 models, none verified, so no behavior change). Not applied on production.
- Reading of the columns in `core/fournisseurs_llm.py`, and `core/capacites_modeles.py` (`modele_sait`, `lecteur_du_media`, `modeles_non_verifies`).
- `scripts/verifier_capacites_modele.py` (tool call test and image test through the real chat path).
- Image translation in the Claude, Gemini and Responses adapters (`test_envoi_images_adaptateurs.py`, 22 tests), behind a barrier: an adapter sends an image only to a model verified with `voit_images = true`, or to the verification probe. Not plugged into the chat yet.
- Rule added to `CLAUDE.md` and `CLAUDE.fr.md`, page `docs/CAPACITES_MODELES.md` and `.fr.md`, index and Supabase notes updated.

## Next steps

1. Run `scripts/verifier_capacites_modele.py` on Railway (the API keys are there) for the 27 active models, and write the results.
2. Run the probe for real (step 1 does it), then plug the direct path into `core/main.py`: send the image to the chosen model when it is verified able to read it, Gemini stays the fallback. The adapters now translate the image, but nothing has been tested against a real provider yet. Meta and Grok are the least known: an error leaves the capacity `NULL`.
3. Videos and audio: no direct path yet, they stay `NULL` and Gemini reads them.
4. Apply the migration on production after validation.
