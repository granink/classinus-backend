# Migrations SQL

Deux formats de nom coexistent (`20261020_nom.sql` et `2026_10_23_nom.sql`), plus des suffixes `b`, `c` pour plusieurs fichiers le même jour. Le tri alphabétique ne donne donc pas l'ordre chronologique. Les fichiers ne sont pas renommés : les migrations déjà appliquées en production gardent leur nom.

Pour voir l'ordre réel : `python scripts/ordre_migrations.py`. Pour vérifier que chaque nom commence par une date lisible : `python scripts/ordre_migrations.py --verifier`.

Les nouvelles migrations s'écrivent au format `AAAA_MM_JJ_nom.sql` (suffixe `b`, `c` si plusieurs le même jour). Il n'existe pas de table de suivi : l'application d'une migration est vérifiée à la main sur l'environnement ciblé (voir docs/DEVELOPPEMENT.md).
