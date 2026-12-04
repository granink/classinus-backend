# Archive des anciennes branches

Cette branche est un rangement, pas une version qui fonctionne. Ne jamais la fusionner dans main.

Chaque ancienne branche a son dossier et son propre commit.

1. `FICHE.md` : nom, date et liste des changements
2. `branche.bundle` : copie exacte de la branche, avec son historique
3. `changements.patch` : les changements lisibles

Reprendre une branche (remplacer NOM par son nom, depuis un dépôt à jour avec main) :

    git show origin/archive:NOM/branche.bundle > /tmp/branche.bundle
    git fetch /tmp/branche.bundle refs/remotes/origin/NOM:refs/heads/NOM

Retirer un travail de l'archive : annuler son commit avec `git revert`.
