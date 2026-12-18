# Vidéos longues explicatives (Manim)

Pour une explication de plusieurs minutes (cours, démonstration pas à pas), Classinus ne passe pas par le bloc `animation`, limité à 120 secondes en MP4. Le modèle travaille scène par scène sur le serveur de montage, avec Manim. Il n'y a pas de voix de synthèse : tout passe par l'image et les sous-titres.

Code : `core/video_longue.py` (logique) et `core/serveur_mcp_video.py` (outils MCP). Tests : `tests/test_video_longue.py`.

## Déroulement

1. `video_longue_creer` : storyboard (titre, scènes avec légende et durée prévue). Renvoie `projet_id`.
2. `video_longue_rendre_scene` : une scène de code Manim, rendue seule. En cas d'erreur, la fin du message de Manim revient au modèle, qui corrige et rappelle avec le même numéro. Seule cette scène est refaite.
3. `video_longue_assembler` : ffmpeg colle les scènes en un MP4, un fichier `.srt` est produit, les deux sont publiés comme les autres sorties de montage. Le lien du MP4 écrit dans la réponse ouvre le lecteur vidéo du chat.
4. `video_longue_etat` : reprendre un projet après une interruption.

Chaque appel apparaît dans le chat : la progression (scène 3 sur 12) se voit sans développement frontend.

## Réglages (variables d'environnement)

| Variable | Défaut | Rôle |
|---|---|---|
| `VIDEO_LONGUE_DUREE_MAX_S` | 300 | durée totale maximale (5 minutes) |
| `VIDEO_LONGUE_DUREE_MAX_SCENE_S` | 90 | durée maximale d'une scène |
| `VIDEO_LONGUE_SCENES_MAX` | 40 | nombre maximal de scènes |
| `VIDEO_LONGUE_DELAI_SCENE_S` | 240 | délai de rendu d'une scène, puis le processus est tué |
| `VIDEO_LONGUE_DELAI_ASSEMBLAGE_S` | 300 | délai de l'assemblage |
| `VIDEO_LONGUE_MEMOIRE_MAX_MO` | 4096 | mémoire maximale du processus de rendu |
| `VIDEO_LONGUE_FICHIER_MAX_MO` | 800 | taille maximale d'un fichier écrit par le rendu |
| `VIDEO_LONGUE_CODE_MAX_OCTETS` | 60000 | taille maximale du code d'une scène |
| `VIDEO_LONGUE_QUALITE` | m | `l` 480p, `m` 720p 30 images par seconde, `h` 1080p |

## Sécurité

Le code Manim est du Python écrit par un modèle. Avant exécution : analyse du code (imports autorisés seulement, ni fichier, ni réseau, ni image externe, ni attributs spéciaux, ni commandes LaTeX de lecture de fichier). Puis lancement dans un processus à part : environnement sans les secrets du serveur, limites de mémoire, de processeur et de taille de fichier, arrêt au délai. Ce n'est pas une isolation complète : elle s'ajoute au fait que ce service ne sert qu'au montage. Voir `DECISIONS_SECURITE.fr.md` pour le cadre général.

## Déploiement

- L'image `Dockerfile.montage` installe cairo, pango, ffmpeg, LaTeX léger et `requirements-manim.txt`. Pour se passer de LaTeX (image plus légère, formules `MathTex` impossibles) : `--build-arg VIDEO_LONGUE_LATEX=0`.
- L'image principale n'embarque pas Manim : sur ce service, les outils répondent que Manim n'est pas installé.
- Migration `migrations/2026_12_17_outils_video_longue.sql` : déclare les quatre outils dans `registre_outils_plateforme`.
- Les scènes sont enregistrées dans `projects/video-longue-<id>/` de l'espace de travail de la conversation (sauvegardé comme le reste). Les fichiers intermédiaires lourds de Manim sont supprimés après chaque scène.
