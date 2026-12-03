# Dictée vocale : n'importe quelle langue (route /api/uploads/audio-chat)

[English version](DICTEE_LANGUE_AUTO.md) · **Version française**

Ajouté le 3 décembre 2026 à la demande de Bourama. La dictée de la barre de saisie du chat doit marcher dans n'importe quelle langue, et le texte apparaît maintenant dans le champ pendant que la personne parle (aperçu en direct, construit côté frontend).

## Ce qui n'allait pas

`uploader_audio_chat` (`api/uploads.py`) forçait `language="fr"` pour Whisper. Une phrase en anglais ou dans une autre langue ressortait mal transcrite, ou traduite en sons français.

## Comment ça marche maintenant

- La route accepte un champ de formulaire facultatif `langue`.
  - Absent : le français reste forcé, comme avant. Tous les appelants existants gardent leur comportement (plugin Thonny, dictée des maths, fichier audio joint).
  - `auto` : aucun paramètre `language` n'est envoyé à Whisper, qui détecte la langue lui-même.
  - Un code de deux ou trois lettres (`en`, `es`, `fra`...) : cette langue est imposée.
  - Toute autre valeur : le français, le comportement connu.
- La barre de saisie envoie `auto`, plusieurs fois par dictée : environ toutes les 3 secondes avec l'audio enregistré jusque-là (aperçu en direct, fichier nommé `dictee-apercu.webm`), puis une fois à la fin (`dictee.webm`). Les deux noms commencent par `dictee`, donc rien n'est enregistré dans la bibliothèque (`PREFIXE_NOM_DICTEE`).
- Les hallucinations anglaises sur le silence (`thank you`, `thank you for watching`, `thanks for watching`, `you`) ont été ajoutées à `PHRASES_HALLUCINEES_WHISPER`, car la détection automatique les provoque sur un audio silencieux. Elles sont traitées comme une transcription vide.

## À savoir

- L'aperçu en direct multiplie le nombre d'appels à Whisper par dictée (un toutes les 3 secondes pendant les 45 premières secondes). Si Groq répond par une limite de débit, l'aperçu est ignoré sans bruit côté frontend, mais la transcription finale pourrait échouer aussi. Surveiller les limites Groq du forfait.
- La route vidéo (`/video-chat`) force toujours le français pour sa propre transcription. Elle n'a pas été modifiée.
- Côté frontend : `docs/DICTEE_VOCALE.md` du dépôt `classinus-frontend`.
