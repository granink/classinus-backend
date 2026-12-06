# Voice dictation: any language (route /api/uploads/audio-chat)

**English version** · [Version française](DICTEE_LANGUE_AUTO.fr.md)

Added on 3 December 2026 at Bourama's request. The dictation of the chat input bar must work in any language, and the text now appears in the field while the person speaks (live preview, built on the frontend).

## What was wrong

`uploader_audio_chat` (`api/uploads.py`) forced `language="fr"` for Whisper. Speech in English or in another language came out badly transcribed or translated into French sounds.

## How it works now

- The route takes an optional form field `langue`.
  - Absent: French stays forced, as before. Every existing caller keeps its behaviour (Thonny plugin, maths dictation, attached audio file).
  - `auto`: no `language` parameter is sent to Whisper, which detects the language itself.
  - A code of two or three letters (`en`, `es`, `fra`...): that language is imposed.
  - Any other value: French, the known behaviour.
- The input bar sends `auto`, several times per dictation: about every 3 seconds with the audio recorded so far (live preview, file named `dictee-apercu.webm`), then once at the end (`dictee.webm`). Both names start with `dictee`, so nothing is stored in the library (`PREFIXE_NOM_DICTEE`).
- English silence hallucinations (`thank you`, `thank you for watching`, `thanks for watching`, `you`) were added to `PHRASES_HALLUCINEES_WHISPER`, because automatic detection brings them on silent audio. They are treated like an empty transcription.

## Points to know

- The live preview multiplies the number of Whisper calls per dictation (one every 3 seconds during the first 45 seconds). If Groq answers with a rate limit, the preview is skipped silently on the frontend, but the final transcription could fail too. Watch the Groq limits of the plan.
- The video route (`/video-chat`) still forces French for its own transcription. It was not changed.
- Frontend side: `docs/DICTEE_VOCALE.md` of the `classinus-frontend` repository.
