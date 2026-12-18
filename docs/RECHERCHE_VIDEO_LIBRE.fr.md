> [English version](./RECHERCHE_VIDEO_LIBRE.md) · **Version française**

# Recherche de vidéos libres

Ajoutée le 18/12/2026 à la demande de Bourama : Classinus peut trouver des fichiers vidéo libres et les mettre dans les sites qu'il crée, quand c'est pertinent.

## Deux outils différents, à ne pas confondre

| Outil | Ce qu'il trouve | Usage |
| --- | --- | --- |
| `rechercher_video` | Des liens de pages (YouTube, Vimeo...) | Une vidéo à regarder, à citer, ou à intégrer en YouTube |
| `rechercher_video_libre` | Des fichiers MP4 de banques libres | Une vidéo de fond ou une illustration dans un site |

## Sources

Interrogées en parallèle, une source sans clé est sautée, une panne d'une source ne bloque pas les autres.

| Source | Variable d'environnement | Remarque |
| --- | --- | --- |
| Pexels | `PEXELS_API_KEY` | Même clé que les images. Règles non lues directement : à vérifier sur pexels.com/api/documentation |
| Pixabay | `PIXABAY_API_KEY` | Même clé que les images. Mise en mémoire 24 h obligatoire, intégration directe permise |
| Coverr | `COVERR_API_KEY` | Clé gratuite en essai, 50 requêtes par heure, lien « Videos by Coverr » obligatoire |

Réglages facultatifs : `RECHERCHE_VIDEO_LIBRE_ORDRE` (ordre des sources), `RECHERCHE_VIDEO_LIBRE_CACHE_SECONDES` (jamais moins de 86400), `RECHERCHE_VIDEO_LIBRE_CACHE_MAX`.

## Ce que renvoie l'outil

La clé du JSON est `videos_libres_trouvees`, volontairement différente de `videos` : le détecteur générique de vidéos (`core/execution_outils.py`) afficherait sinon tous les résultats sous la réponse. Le modèle choisit ce qu'il utilise. Ne pas renommer cette clé.

Chaque résultat : `titre`, `fichier` (MP4 jusqu'à 1920 pixels), `fichier_leger` (téléphone, parfois absent), `image_attente`, `duree_secondes`, `largeur`, `hauteur`, `credit`, `source_url`, `fournisseur`, `mention`.

## Mentions obligatoires

Chaque fournisseur exige un lien visible. Le modèle doit écrire, dans le pied de page du site, le texte et l'adresse du champ `mention` de chaque fournisseur utilisé. Cette règle est dans l'outil et dans le skill `conception-interface`.

## Vidéo YouTube dans un site

Décrite dans le skill `conception-interface` (sections Vidéos) : `rechercher_video` pour trouver, intégration `youtube-nocookie.com` dans une boîte 16:9, jamais en lecture automatique, toujours un lien « Voir sur YouTube » dessous, seulement sur demande ou quand c'est utile.

## À vérifier au premier vrai essai

Non testé avec de vraies clés ni dans un vrai site publié au moment de l'écriture : les réponses des trois API suivent leur documentation, mais seuls des tests simulés ont tourné. À contrôler en production : une vidéo de fond qui se lit, et l'intégration YouTube dans l'iframe isolée d'un site publié (certaines vidéos refusent l'intégration, d'où le lien de secours).
