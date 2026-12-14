# Chantier : capacités des modèles

[English version](README.md) · [Français]

Branche : `feat/capacites-modeles` (depuis `main`). Ce dossier est supprimé avant la fusion, voir `CLAUDE.fr.md`.

## Mission (responsable du projet, 14 décembre 2026)

Certains modèles du sélecteur ne voient pas les images, ne voient pas les vidéos, n'entendent pas l'audio, ou n'appellent pas d'outils. D'autres savent tout faire ou une partie. Un média doit arriver à un modèle capable de le lire. Aujourd'hui un seul modèle (Gemini) lit toutes les images et toutes les images extraites des vidéos.

## Décisions du responsable du projet

- Pas d'inventaire manuel des modèles : les capacités sont trouvées par une vérification automatique à chaque ajout de modèle.
- La vérification est toujours faite avant l'ajout du modèle.
- Gemini reste le lecteur de secours quand le modèle choisi ne sait pas lire un média lui-même.
- Quand le modèle choisi sait lire le média, il le reçoit directement.

## État

Fait et testé (16 tests, `test_capacites_modeles.py`) :
- Colonnes `voit_images`, `voit_videos`, `entend_audio`, `appelle_outils`, `capacites_verifiees_le` dans `modeles_llm`. Appliquées sur Classinus Staging (28 modèles, aucun vérifié, donc aucun changement de comportement). Pas appliquées en production.
- Lecture des colonnes dans `core/fournisseurs_llm.py`, et `core/capacites_modeles.py` (`modele_sait`, `lecteur_du_media`, `modeles_non_verifies`).
- `scripts/verifier_capacites_modele.py` (test d'appel d'outil et test d'image par le vrai chemin du chat).
- Règle ajoutée à `CLAUDE.md` et `CLAUDE.fr.md`, page `docs/CAPACITES_MODELES.md` et `.fr.md`, index et notes Supabase mis à jour.

## Suite

1. Lancer `scripts/verifier_capacites_modele.py` sur Railway (les clés API y sont) pour les 27 modèles actifs, et écrire les résultats.
2. Envoyer une image directement au modèle choisi quand il est vérifié capable de la lire. Seules les routes OpenRouter et Vultr traduisent un message d'image aujourd'hui : les adaptateurs Claude, Gemini et Responses (GPT, Grok, Meta) doivent le faire, et il faut le tester en vrai.
3. Vidéos et audio : pas encore de chemin direct, ils restent `NULL` et Gemini les lit.
4. Appliquer la migration en production après validation.
