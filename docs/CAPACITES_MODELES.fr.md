# Capacités des modèles

[English version](CAPACITES_MODELES.md) · [Français]

Chaque modèle du sélecteur a quatre capacités stockées dans la table Supabase `modeles_llm` :

| Colonne | Sens |
|---|---|
| `voit_images` | Le modèle lit une image qu'on lui envoie directement |
| `voit_videos` | Le modèle lit une vidéo qu'on lui envoie directement |
| `entend_audio` | Le modèle entend un audio qu'on lui envoie directement |
| `appelle_outils` | Le modèle appelle des outils |
| `capacites_verifiees_le` | Date de la dernière vérification |

Valeurs : `true` vérifié et capable, `false` vérifié et incapable, `NULL` pas vérifié. Un modèle pas vérifié est traité comme incapable, donc rien ne change pour lui : Gemini lit le média et passe la description, comme avant.

## Où c'est dans le code

- `core/fournisseurs_llm.py` lit les colonnes avec le reste de la configuration des modèles (cache d'une minute, jamais sur le chemin d'un message) et les garde dans la clé `capacites` de chaque modèle.
- `core/capacites_modeles.py` répond à `modele_sait(id_modele, capacite)` et `lecteur_du_media(id_modele, type_media)`. Le lecteur est le modèle lui-même s'il est vérifié capable de lire le média, et Gemini sinon.
- `scripts/verifier_capacites_modele.py` teste réellement un modèle avant son ajout et écrit le SQL de la migration. `--tous-les-modeles` liste les modèles pas encore vérifiés.
- Migration : `migrations/2026_12_14_capacites_modeles.sql`.

## État actuel

Les colonnes, la lecture, le script de vérification et la traduction des images par les trois adaptateurs natifs existent (`core/adaptateur_claude.py`, `core/adaptateur_gemini.py`, `core/adaptateur_responses.py` pour GPT, Grok et Meta). Un adaptateur n'envoie une image qu'à un modèle vérifié capable de la voir (`ClientCompatible.images_permises`) ; pour tout autre modèle l'image est écartée comme avant. Images acceptées : JPEG, PNG et WebP envoyées en data URL, tout le reste est signalé au modèle par une courte note.

Envoi direct (`core/main.py`) : quand le modèle choisi est vérifié capable de voir, il reçoit l'image lui-même, sans passer par Gemini (`parties_images_directes`). Gemini reste le lecteur pour les modèles non vérifiés, le mode automatique, DeepSeek, les images extraites d'une vidéo, les formats non acceptés, plus de 20 images ou plus de 3,5 Mo au total. `voit_videos` et `entend_audio` n'ont pas encore de chemin direct et restent `NULL`.
