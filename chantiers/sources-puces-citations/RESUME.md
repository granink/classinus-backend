# Sources du chat : puces dans le texte (partie serveur)

- **Statut** : poussé sur staging le 04/12, à vérifier en production par Bourama
- **Dernière mise à jour** : 2026-12-04
- **Dépôts concernés** : classinus-backend (cette partie) et classinus-frontend (cause de l'échec et puce, voir sa fiche du même nom)
- **Branche** : `staging`

## Ce qui est fait ici
C'est l'IA qui écrit les marqueurs `[[n]]` après chaque passage qui s'appuie sur la source n (décision de Bourama le 04/12).
- Consigne de base `<citations_sources>` : `REGLE_CITATIONS_SOURCES` dans `core/profils_agents.py`, ajoutée aux consignes dans `core/construction_system_prompt.py` pour tous les clients sauf Thonny (le panneau Thonny n'affiche aucun élément du site).
- Note avec les numéros à utiliser, ajoutée au résultat de chaque outil sourcé dans `_traiter_appels` (`core/execution_outils.py`).
- La numérotation des sources (`numero`) et l'événement `sources` n'ont pas changé.

## Historique
Cette consigne et cette note existaient avant le 02/09 et avaient été retirées à la demande de Bourama parce que les puces ne s'affichaient pas. La vraie cause était côté appli (adresses `citation:n` vidées par le moteur de rendu), pas l'IA.

## Pour l'IA qui reprend ce chantier
- Ne pas ajouter de texte de page (`extrait`) aux sources web : cela changerait l'affichage de la ligne d'outils, que Bourama ne veut pas toucher.
