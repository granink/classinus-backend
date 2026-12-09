[English version](README.md) · **Version française**

# Registre des travaux en cours

Ce dossier contient les travaux qui n'ont pas encore été confirmés comme terminés par le responsable du projet. C'est un registre de coordination, pas une liste des fonctionnalités du produit.

> **Important :** les entrées sont des notes issues de sessions de travail antérieures. Leur statut peut avoir changé. Avant de reprendre un élément, vérifier la branche actuelle, le code, les tests et le déploiement. Une note dans ce fichier ne prouve pas qu'une fonctionnalité est disponible pour les utilisateurs.

## Règles de travail

1. Expliquer les travaux techniques dans un langage clair et éviter le jargon inutile.
2. Ne pas deviner lorsqu'une décision produit ou un critère d'acceptation manque. Noter explicitement l'incertitude.
3. Considérer les résumés comme du contexte historique. Vérifier le dépôt et la branche réels avant de s'y fier.
4. Employer le nom **Classinus** dans les textes visibles. Conserver les identifiants du code.
5. Retirer un chantier de ce registre uniquement après fusion et vérification du résultat par le responsable du projet.
6. Supprimer une branche uniquement après fusion de ses modifications et vérification du résultat. Si la suppression est bloquée, consigner la branche dans `branches-a-supprimer/`.

## Qu'est-ce qu'un chantier ?

Un chantier est une modification en plusieurs étapes qui n'a pas encore été fusionnée ou acceptée. Un élément fusionné qui attend encore la vérification du responsable du projet reste ouvert jusqu'à cette vérification.

## Organisation des dossiers

- Un dossier par chantier, nommé en minuscules avec des tirets.
- Chaque dossier contient un fichier `RESUME.md` indiquant l'objectif, le statut actuel, les dépôts concernés, les branches, les travaux terminés et les questions ouvertes.
- `_modele/RESUME.md` est le modèle des nouveaux chantiers.

## Entrées actuelles

- [Coût d'entrée des modèles : cache de prompt](cache-prompt-cout-entree/RESUME.md) : les anciennes notes indiquent que deux correctifs ont été fusionnés dans `main` le 1er décembre, avec une vérification en production encore attendue. Elles mentionnent aussi une branche de phase 1 nommée `feat/journal-outils-paliers` ; cette branche ne figurait pas dans la liste des branches consultée le 6 décembre. Vérifier le code réellement restant avant de reprendre ce chantier.
- [Permissions des outils : autoriser, demander, bloquer](permissions-outils/RESUME.md) : la note initiale mentionne `feat/permissions-outils`, qui ne figurait pas dans la liste des branches consultée le 6 décembre. Une autre branche, `feat/permissions-outils-sur-main`, existe ; ne pas supposer qu'il s'agit du même travail sans comparer ses modifications.
- [Page Bambara : recherche d'images et de vidéos](page-bambara-visuels/RESUME.md) : les notes décrivent du travail dans `staging`. Ne pas le présenter comme faisant partie du code de production sans vérifier sa présence dans `main` et dans l'application déployée.
- [La conversation ne doit pas attendre avant l'envoi de la question au modèle](chat-ne-rien-attendre-avant-la-question/RESUME.md) : les notes décrivent du travail effectué directement sur `main` à partir du 2 décembre et listent des groupes et vérifications restants. Revérifier le code et les tests actuels avant d'affirmer que le travail est terminé.
- [Sites publiés](sites-publies/RESUME.fr.md) : la note du 6 décembre décrit des changements backend dans `main`, notamment la republication après modification des fichiers du workspace. Elle consigne la migration comme appliquée en production, mais l'état réel de la base n'a pas été vérifié indépendamment pendant cet audit. Les tests associés existent dans le dépôt, mais n'ont pas été exécutés ici.
- [Sources citées dans le texte de la conversation](sources-puces-citations/RESUME.fr.md) : la note du 5 décembre consigne des changements serveur dans `main` ; le comportement en production attend encore la vérification du responsable du projet. La présence du prompt et du code helper ne prouve pas qu'un parcours de citation réel fonctionne.
- [Correctifs de l'audit de sécurité](correctifs-audit-securite/RESUME.md) : correction des six premiers points de l'audit du dépôt du 7 décembre (jetons OAuth chiffrés, Row Level Security garantie, proxy du socket Docker, en-têtes de sécurité, mises à jour signées). Code et migration Supabase faits ; reste à définir la clé de chiffrement sur Railway et à redéployer le service de boîtes.

## Source de vérité

L'implémentation actuelle est le code de la branche examinée, appuyé par les tests et la configuration. Ce registre sert uniquement à retrouver les travaux inachevés ou en attente de validation. Il ne doit pas être utilisé seul pour affirmer qu'une fonctionnalité est activée.
