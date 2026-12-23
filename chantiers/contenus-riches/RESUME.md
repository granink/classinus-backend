# Contenus riches du chat

- **Statut** : graphiques refaits et poussés sur staging puis repris dans main (16/12), à vérifier par Bourama ; les autres contenus restent à faire
- **Dernière mise à jour** : 2026-12-16
- **Dépôts concernés** : classinus-frontend et classinus-backend
- **Branche** : `main` (aussi sur `staging`)

## Le but, en langage clair
Corriger les contenus riches du chat (certains dans leur taille, d'autres en entier). Couleurs des graphiques choisies par Classinus lui-même.

## Fait
- Courbes, aires, barres (groupées, empilées, couchées), camembert et anneau : titres, unités, axes, légende, valeurs, pourcentages, total, source, téléchargement.
- Code : `components/chat/GraphiqueDonnees.tsx`, `components/chat/graphique/`, `lib/graphiques.ts`, test `tests/verifier-graphiques.mjs`, consigne dans `core/profils_agents.py`.

## Reste
Liste numérotée des autres contenus riches (1 à 28 dans la conversation avec Bourama), à traiter un par un avec lui.
