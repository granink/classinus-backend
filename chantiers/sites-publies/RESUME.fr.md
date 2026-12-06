> [English version](./RESUME.md) · **Version française**

# Sites publiés : état backend

> Note technique du 6 décembre 2026. Elle décrit l'état du code selon le relevé de chantier. La migration est indiquée comme appliquée en production dans la note d'origine ; cette affirmation n'a pas été vérifiée indépendamment dans le projet Supabase pendant le nettoyage. Les tests cités n'ont pas été exécutés pendant cet audit.

Demande initiale : corriger quatre problèmes sur les sites publiés par Classinus (action `publier_page`) :

1. Les sites cassaient dès qu'on changeait de section ou de page : une seule page était servie et les liens `#section` chargeaient Classinus dans l'iframe.
2. Le lien de partage ouvrait une page Classinus avec son en-tête, son bouton et son pied de page au lieu du site seul.
3. Une mise à jour du site ne changeait pas le lien tant que le modèle ne republiait pas manuellement.
4. Le panneau à droite de la conversation ne se rechargeait pas après une mise à jour.

## Implémentation enregistrée dans main

- `core/publication_page_workspace.py` : `assembler_site` embarque les autres pages HTML liées (balise JSON `#dj-pages`, limite `PUBLICATION_PAGES_MAX`) ; fonction `republier_conversation`.
- `core/partages_visuels.py` : version publique (`version`), `obtenir_version_publique`, source du partage et mise à jour sans écriture lorsque le code est identique.
- `core/outils_execution_code.py` : après `write_file`, `edit_file`, `run_code` et `run_command`, republication automatique des sites publiés depuis la conversation.
- `api/partages_visuels.py` : route `GET /{id}/version`.
- Migration : `migrations/2026_12_06_partages_sites_source.sql`. La note d'origine affirme qu'elle a été appliquée à la base de production le 6 décembre ; cet audit n'a pas interrogé le schéma réel pour le confirmer.
- Tests cités dans la note : `test_push_publication_workspace.py` et `test_partages_visuels.py`. Leur présence ne signifie pas qu'ils ont été exécutés pendant ce nettoyage.

Frontend : [granink/classinus-frontend, sites publiés](https://github.com/granink/classinus-frontend/blob/main/chantiers/sites-publies/RESUME.md).

## Périmètre de vérification

Cette note décrit l'implémentation enregistrée dans `main`. Elle ne certifie pas le déploiement actuel, l'application de la migration dans la base réelle ni le fonctionnement des rechargements automatiques en production. Ces points nécessitent des vérifications en direct distinctes.
