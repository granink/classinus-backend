# Long explainer videos (Manim)

For an explanation lasting several minutes (a lesson, a step by step proof), Classinus does not use the `animation` block, which is limited to 120 seconds as MP4. The model works scene by scene on the montage server, with Manim. There is no synthetic voice: everything goes through the picture and the subtitles.

Code: `core/video_longue.py` (logic) and `core/serveur_mcp_video.py` (MCP tools). Tests: `tests/test_video_longue.py`.

## Flow

1. `video_longue_creer`: storyboard (title, scenes with caption and planned duration). Returns `projet_id`.
2. `video_longue_rendre_scene`: one scene of Manim code, rendered alone. On failure, the end of Manim's message goes back to the model, which fixes the code and calls again with the same number. Only that scene is redone.
3. `video_longue_assembler`: ffmpeg joins the scenes into one MP4, an `.srt` file is produced, and both are published like other montage outputs. The MP4 link written in the reply opens the chat video player.
4. `video_longue_etat`: resume a project after an interruption.

Each call shows in the chat, so progress (scene 3 of 12) is visible without frontend work.

## Settings (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `VIDEO_LONGUE_DUREE_MAX_S` | 300 | maximum total duration (5 minutes) |
| `VIDEO_LONGUE_DUREE_MAX_SCENE_S` | 90 | maximum duration of one scene |
| `VIDEO_LONGUE_SCENES_MAX` | 40 | maximum number of scenes |
| `VIDEO_LONGUE_DELAI_SCENE_S` | 240 | render timeout for one scene, then the process is killed |
| `VIDEO_LONGUE_DELAI_ASSEMBLAGE_S` | 300 | assembly timeout |
| `VIDEO_LONGUE_MEMOIRE_MAX_MO` | 4096 | maximum memory of the render process |
| `VIDEO_LONGUE_FICHIER_MAX_MO` | 800 | maximum size of a file written by the render |
| `VIDEO_LONGUE_CODE_MAX_OCTETS` | 60000 | maximum size of a scene's code |
| `VIDEO_LONGUE_QUALITE` | m | `l` 480p, `m` 720p at 30 frames per second, `h` 1080p |

## Security

Manim code is Python written by a model. Before running it, the code is analysed (allowed imports only; no files, network, external images, special attributes, or LaTeX commands that read files). It then runs in a separate process: environment without the server's secrets, limits on memory, processor and file size, killed at the timeout. This is not full isolation: it adds to the fact that this service only does montage. See `DECISIONS_SECURITE.md` for the general frame.

## Deployment

- The `Dockerfile.montage` image installs cairo, pango, ffmpeg, light LaTeX and `requirements-manim.txt`. To skip LaTeX (lighter image, `MathTex` formulas impossible): `--build-arg VIDEO_LONGUE_LATEX=0`.
- The main image does not ship Manim: on that service the tools answer that Manim is not installed.
- Migration `migrations/2026_12_17_outils_video_longue.sql` declares the four tools in `registre_outils_plateforme`.
- Scenes are stored in `projects/video-longue-<id>/` of the conversation's workspace (saved like the rest). Manim's heavy intermediate files are deleted after each scene.
