# Mes créations (Bibliothèque) et animations

- **Statut** : code fait des deux côtés et poussé sur la branche `feat/mes-creations` (organisation GitHub `granink`), pas encore fusionné dans staging ni vérifié en production
- **Dernière mise à jour** : 2026-12-06
- **Dépôts concernés** : classinus-backend (ce dossier) et classinus-frontend (même dossier de chantier)
- **Branche(s)** : `feat/mes-creations`, créée à partir de staging (frontend c3991dd, backend 4617e57), poussée telle quelle sur ordre de Bourama, sans rebase : il s'en occupe

## Le but, en langage clair
1. **Mes créations** : un seul espace dans la Bibliothèque, avec deux onglets (animations, fiches), qui range tout seul ce que l'IA a créé, y compris l'ancien. Si une conversation est supprimée, ses créations disparaissent aussi (décision de Bourama).
2. **L'IA choisit seule** entre animation (lecteur) et widget interactif ; si la personne nomme clairement l'un des deux, elle le respecte.
3. **Sous-titres** : toujours écrits par l'IA (sauf demande contraire), et affichés aussi dans la vidéo 16:9, pas seulement en 9:16.
4. La limite de 2 minutes par vidéo reste.

## Ce qui est fait
- Serveur : `api/creations.py` (liste lue dans l'historique, aucune nouvelle table, donc rien à ajouter à la purge de compte), branché dans `api/main.py`, erreur `IMPOSSIBLE_DE_CHARGER_LES_CREATIONS` en français et anglais.
- Consignes de l'IA réécrites dans `core/profils_agents.py` (choix animation/widget, sous-titres).
- Site : page `/bibliotheque/mes-creations`, composants dans `components/creations/`, section ajoutée à la Bibliothèque, bulle d'aide, page publique `/decouvrir/bibliotheque/mes-creations`, textes français et anglais, bande de sous-titres en 16:9 dans `styleRenduVideo.ts`.
- Documentation : `docs/MES_CREATIONS.md` et `.fr.md`, index mis à jour.
- Vérifié : types TypeScript sans erreur, contrôles du dépôt (couleurs, contrôles natifs) passés, extraction des blocs essayée sur un exemple. Dans l'historique de production : 42 réponses avec animation et 106 avec fiche, chez 17 personnes (comptage du 22/10, sans lire le contenu).

## Ce qui reste à faire
1. Fusionner `feat/mes-creations` dans `staging` (Bourama s'en occupe), puis faire vérifier en production par Bourama : onglets, anciennes créations, lecture d'une animation, sous-titres dans une vidéo 16:9.
2. Les noms des deux onglets (« Animations », « Fiches ») sont à valider avec Bourama.

## Points ouverts
- Les versions non affichées d'une réponse régénérée sont listées aussi (choix fait, à confirmer).
