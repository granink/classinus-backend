# Skills trouvés sur GitHub et dans le catalogue public, montrés dans la conversation

- **Statut** : en pause, poussé tel quel sur ordre de Bourama le 06/12 pour continuer ailleurs (backend écrit et testé en local, frontend écrit mais jamais compilé ni testé, rien d'essayé sur un vrai serveur)
- **Dernière mise à jour** : 2026-12-06
- **Dépôts concernés** : classinus-backend, classinus-frontend, Railway (variable d'environnement)
- **Branche(s)** : `feat/skills-github` dans les deux dépôts

## Le but, en langage clair
Classinus peut chercher les skills que les gens publient sur GitHub, et ceux du catalogue public de Classinus, puis les montrer dans la conversation. La personne clique pour voir l'aperçu, puis clique elle-même sur Ajouter. Classinus ne cherche jamais seul : il cherche si on le lui demande, ou propose de chercher et attend le oui.

## Ce qui est déjà fait
- Backend : `core/skills_github.py`, `api/skills_github.py`, actions `chercher_github` et `consulter_github` de l'outil `gerer_comportement_public`, bloc `skills` dans les consignes d'affichage, messages d'erreur français et anglais, documentation dans `docs/chantiers/skills-github/`, tests `test_skills_github.py`.
- Les tests proches passent (skills, permissions des outils, i18n, consignes d'affichage). Un test existant, `test_synchro_skills_demarrage`, échoue quand il est lancé après d'autres tests, avec ou sans ce chantier ; seul, il passe.

## Ce qui reste à faire
1. Frontend : voir la liste détaillée dans `chantiers/skills-github/RESUME.md` du dépôt classinus-frontend (types, messages d'erreur, tests, documentation, essai à l'écran).
2. Ajouter la variable `GITHUB_TOKEN_RECHERCHE` (jeton GitHub en lecture seule) sur Railway pour la recherche dans le code. Sans elle, la recherche passe par les dépôts, moins précise.
3. Essayer sur le staging, puis fusionner dans `main`.
4. Une fois fusionné et vérifié par Bourama : supprimer ce dossier, sa ligne dans `chantiers/README.md`, et la branche (local et GitHub).

## Décisions prises par Bourama
- Classinus cherche sur GitHub et dans les skills publics de Classinus.
- Il ne cherche pas seul : sur demande, ou après avoir proposé et reçu l'accord.
- La personne clique elle-même pour voir les aperçus et pour ajouter.

## Points ouverts
- Faut-il aussi que l'IA ne puisse plus ajouter elle-même un skill du catalogue de Classinus (l'action `activer` existe toujours, après accord dans la conversation) ? Laissé tel quel en attendant sa réponse.
- Un même skill GitHub ajouté deux fois crée deux copies : pas de détection de doublon pour l'instant.

## Pour l'IA qui reprend ce chantier
Relire `docs/chantiers/skills-github/README.md`, vérifier `git log` de la branche `feat/skills-github` dans les deux dépôts, relancer `test_skills_github.py`.

- 06/12 : branche non remise à jour sur `main`, sans rebase, sur ordre de Bourama ; d'autres chantiers ont pu toucher `core/profils_agents.py`, `core/erreurs.py` ou `api/main.py`.
