> **English version** · [Français](./RECHERCHE_VIDEO_LIBRE.fr.md)

# Free video search

Added on 18 Dec 2026 at Bourama's request: Classinus can find free video files and put them in the sites it builds, when that is relevant.

## Two different tools, not to be confused

| Tool | What it finds | Use |
| --- | --- | --- |
| `rechercher_video` | Page links (YouTube, Vimeo...) | A video to watch, quote, or embed from YouTube |
| `rechercher_video_libre` | MP4 files from free stock libraries | A background video or illustration inside a site |

## Sources

Queried in parallel. A source without a key is skipped, and one source failing never blocks the others.

| Source | Environment variable | Note |
| --- | --- | --- |
| Pexels | `PEXELS_API_KEY` | Same key as images. Rules not read directly: check pexels.com/api/documentation |
| Pixabay | `PIXABAY_API_KEY` | Same key as images. 24 hour caching is required, direct embedding is allowed |
| Coverr | `COVERR_API_KEY` | Free trial key, 50 requests per hour, a "Videos by Coverr" link is required |

Optional settings: `RECHERCHE_VIDEO_LIBRE_ORDRE` (source order), `RECHERCHE_VIDEO_LIBRE_CACHE_SECONDES` (never below 86400), `RECHERCHE_VIDEO_LIBRE_CACHE_MAX`.

## What the tool returns

The JSON key is `videos_libres_trouvees`, deliberately different from `videos`: the generic video detector (`core/execution_outils.py`) would otherwise show every result under the answer. The model chooses what it uses. Do not rename this key.

Each result: `titre`, `fichier` (MP4 up to 1920 pixels), `fichier_leger` (phone, sometimes missing), `image_attente`, `duree_secondes`, `largeur`, `hauteur`, `credit`, `source_url`, `fournisseur`, `mention`.

## Required credits

Each provider requires a visible link. The model must write, in the site footer, the text and address of the `mention` field of every provider it used. This rule is in the tool and in the `conception-interface` skill.

## YouTube video in a site

Described in the `conception-interface` skill (Videos section): find it with `rechercher_video`, embed with `youtube-nocookie.com` in a 16:9 box, never autoplay, always a "Watch on YouTube" link below, only on request or when it helps.

## To check on the first real try

Not tested with real keys nor inside a real published site at the time of writing: the three APIs follow their documentation, but only simulated tests ran. To check in production: a background video that plays, and the YouTube embed inside a published site's isolated iframe (some videos refuse embedding, hence the fallback link).
