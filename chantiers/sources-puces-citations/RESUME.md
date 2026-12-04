# Sources du chat : puces dans le texte (partie serveur)

- **Statut** : code écrit le 04/12, pas encore vu en production par Bourama
- **Dernière mise à jour** : 2026-12-04
- **Dépôts concernés** : classinus-backend (cette partie) et classinus-frontend (le gros du chantier, voir sa fiche du même nom)
- **Branche** : `staging`

## Ce qui est fait ici
Chaque source issue d'une recherche web ou d'une lecture de page (fonction des sources web de `core/execution_outils.py`) envoie maintenant `extrait` : le texte de la page renvoyé par l'outil, nettoyé et coupé à `LONGUEUR_MAX_EXTRAIT_SOURCE_WEB` (1500 caractères). L'appli s'en sert pour placer la puce de la source à côté de la phrase qui s'appuie dessus, et pour montrer le début du passage au survol.

## À savoir
- Le champ `extrait` existait déjà pour la bibliothèque (avec `url_extrait`). Pour le web il n'y a pas de `url_extrait` : aucune deuxième puce « passage exact » n'apparaît.
- L'IA ne doit pas recevoir de consigne pour placer des numéros de sources dans son texte : le placement est fait par l'appli (essais précédents désactivés le 02/09).
