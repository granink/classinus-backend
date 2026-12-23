# class-tech est désactivé volontairement

[English version](CLASS_TECH_DESACTIVE.md) · [Français]

Le serveur d'outils de diagnostic `class-tech` (nom de serveur MCP `diagnostic_classtech`, variable `CLASSTECH_URL_MCP`) a été **désactivé volontairement par le propriétaire du projet**. Ce n'est pas un bug et il ne doit pas être réparé.

Ce qui se voit de l'extérieur, et qui est normal :

- L'application Coolify `class-tech` est arrêtée (`exited`, affichée comme non saine).
- L'adresse par défaut `https://class-tech.up.railway.app/mcp/diagnostic` répond 404.
- Les logs de production contiennent une ligne `ERREUR MCP listing (diagnostic_classtech)` avec « Not Found ». Classinus fonctionne sans lui, car la conversation n'attend jamais un serveur d'outils en panne.

Règles pour toute personne qui travaille dans ce dépôt :

- Ne pas redémarrer, redéployer ni recréer `class-tech`, et ne pas changer `CLASSTECH_URL_MCP` pour faire disparaître l'erreur.
- Ne pas le ranger parmi les défauts dans un audit des limites ou de la santé.
- Le réactiver est une décision du propriétaire du projet seul, donnée par écrit.
