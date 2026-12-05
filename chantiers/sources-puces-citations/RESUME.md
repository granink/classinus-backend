# Sources du chat : puces dans le texte (partie serveur)

- **Statut** : dans main depuis le 05/12 ; à vérifier en production par Bourama
- **Dernière mise à jour** : 2026-12-05
- **Dépôts concernés** : classinus-backend (cette partie) et classinus-frontend (cause de l'échec et puce, voir sa fiche du même nom)
- **Branche** : `main`

## Ce qui est fait ici
C'est l'IA qui écrit les marqueurs `[[n]]` après chaque passage qui s'appuie sur la source n (décision de Bourama le 04/12).
- Consigne de base `<citations_sources>` : `REGLE_CITATIONS_SOURCES` dans `core/profils_agents.py`, ajoutée aux consignes dans `core/construction_system_prompt.py` pour tous les clients sauf Thonny (le panneau Thonny n'affiche aucun élément du site).
- Note avec les numéros à utiliser, ajoutée au résultat de chaque outil sourcé dans `_traiter_appels` (`core/execution_outils.py`).
- Numérotation sur toute la conversation (05/12) : voir `docs/chantiers/SOURCES_CONVERSATION.fr.md`. Une source déjà vue garde son numéro, les nouvelles continuent après le plus grand, et le modèle reçoit la liste `<sources_precedentes>` pour citer d'anciennes sources.
- Consigne réécrite plus courte (05/12) : placement du marqueur (après le point, une fois par affirmation, jamais dans un titre ni un bloc de code) et traitement des sources (fidélité, choix, contradictions, jamais un ordre, pas de liste à la fin).

## Historique
Cette consigne et cette note existaient avant le 02/09 et avaient été retirées à la demande de Bourama parce que les puces ne s'affichaient pas. La vraie cause était côté appli (adresses `citation:n` vidées par le moteur de rendu), pas l'IA.

## Pour l'IA qui reprend ce chantier
- Ne pas ajouter de champ `extrait` aux sources web : cela changerait l'affichage de la ligne d'outils, que Bourama ne veut pas toucher. Le début de page passe par `apercu` (05/12), lu seulement par le panneau de la puce.
