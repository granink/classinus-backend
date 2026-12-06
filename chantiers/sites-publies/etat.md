# Sites publiés (06/12/2026)

Demande de Bourama : quatre problèmes sur les sites publiés par Classinus (action `publier_page`).

1. Les sites cassaient dès qu'on changeait de section ou de page : une seule page était servie, et les liens `#section` chargeaient Classinus dans l'iframe.
2. Le lien de partage ouvrait une page de Classinus (en-tête, bouton, pied de page) au lieu du site seul.
3. Une mise à jour du site ne changeait pas le lien tant que le modèle ne republiait pas à la main.
4. Le panneau à droite du chat ne se rechargeait pas après une mise à jour.

## Fait (backend, branche main)
- `core/publication_page_workspace.py` : `assembler_site` embarque les autres pages `.html` liées (balise JSON `#dj-pages`, limite `PUBLICATION_PAGES_MAX`), `republier_conversation`.
- `core/partages_visuels.py` : version publique (`version`), `obtenir_version_publique`, source du partage, mise à jour sans écriture si le code est identique.
- `core/outils_execution_code.py` : après `write_file`, `edit_file`, `run_code`, `run_command`, republication automatique des sites publiés depuis la conversation.
- `api/partages_visuels.py` : `GET /{id}/version`.
- Migration `migrations/2026_12_06_partages_sites_source.sql` (appliquée sur la base de production le 06/12).
- Tests : `test_push_publication_workspace.py`, `test_partages_visuels.py`.

## Frontend : voir ../../fe/chantiers/sites-publies/etat.md
