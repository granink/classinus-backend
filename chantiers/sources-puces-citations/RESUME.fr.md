> [English version](./RESUME.md) · **Version française**

# Sources de la conversation : marqueurs de citation (backend)

- **Statut :** la note de travail indique que les changements serveur sont dans `main` depuis le 5 décembre. Le comportement en production attend encore la vérification du responsable du projet.
- **Dernière mise à jour de la note :** 5 décembre 2026.
- **Dépôts concernés :** `granink/classinus-backend` (consignes serveur et numérotation) et `granink/classinus-frontend` (rendu et affichage).

## Rôle du backend

L'IA écrit des marqueurs tels que `[[n]]` après chaque passage qui s'appuie sur la source numéro `n`. Le backend fournit la consigne système et le contexte des sources numérotées.

- Consigne de base `<citations_sources>` : `REGLE_CITATIONS_SOURCES` dans `core/profils_agents.py`, ajoutée aux prompts par `core/construction_system_prompt.py` pour les clients autres que Thonny.
- Une note contenant les numéros de sources est ajoutée au résultat de chaque outil sourcé dans `_traiter_appels` de `core/execution_outils.py`.
- Numérotation sur toute la conversation : une source déjà vue garde son numéro ; les nouvelles continuent après le plus grand numéro. Le modèle reçoit `<sources_precedentes>` afin de citer des sources de messages antérieurs. La note de travail d'origine renvoie à `docs/chantiers/SOURCES_CONVERSATION.fr.md`.
- La consigne a été raccourcie le 5 décembre pour préciser le placement des marqueurs et les règles de traitement des sources.

## Historique

La consigne et la note existaient avant le 2 septembre, puis avaient été retirées parce que les puces de citation ne s'affichaient pas. La note de travail attribue le véritable échec au moteur de rendu frontend qui supprimait les adresses `citation:n`, et non à la consigne de l'IA elle-même.

## Dépendance frontend

La puce et le panneau sont décrits dans [la note de travail frontend](https://github.com/granink/classinus-frontend/blob/main/chantiers/sources-puces-citations/RESUME.fr.md). Le correctif de rendu frontend et la consigne de numérotation backend doivent tous deux être présents pour obtenir le parcours complet visible par l'utilisateur.

## Vérifications restantes

La note initiale demande au responsable du projet de vérifier le résultat complet en production. La présence de la consigne de prompt et du code de numérotation ne prouve pas qu'un modèle réel écrive systématiquement des marqueurs valides ni que le frontend les affiche correctement pour chaque modèle.
