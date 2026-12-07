# Skills trouvés sur GitHub et dans le catalogue public, montrés dans la conversation

- **Statut** : code terminé et testé, main intégré dans la branche, en attente de l'essai connecté sur le staging
- **Dernière mise à jour** : 2026-12-07
- **Dépôts concernés** : classinus-backend, classinus-frontend, Railway (variable d'environnement)
- **Branche(s)** : `feat/skills-github` dans les deux dépôts

## Fait
- Recherche, aperçu, ajout par clic, sans doublon (colonne `skills.origine_github`, migration appliquée sur les bases de production et de staging).
- Messages d'erreur et documentation en français et en anglais, entrée de FAQ, bouton retour du téléphone.
- Aperçu vérifié à l'écran avec un serveur simulé : téléphone et ordinateur, clair et sombre.

## Reste
1. Créer un jeton GitHub en lecture seule et le mettre dans `GITHUB_TOKEN_RECHERCHE` (Coolify, staging puis production). Sans lui, GitHub limite à 60 lectures par heure pour tout le serveur.
2. Essai connecté sur le staging (demande, liste, aperçu, ajout, page Skills) et app native.
3. Après accord de Bourama : retirer ce dossier, fusionner dans `main`, supprimer les branches.

## Point ouvert
- L'action `activer` permet toujours à l'IA d'ajouter un skill du catalogue Classinus après un oui. La retirer ?

## Connu
- `test_erreur_tour::test_la_confirmation_reste_comme_avant` échoue aussi sur `main`.
