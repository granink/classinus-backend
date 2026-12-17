# Tâches de fond : plus aucune vérification à l'aveugle (17/12/2026)

## Fait
- core/reveils.py : chaque tâche dort et se réveille quand un travail est écrit (filet de 15 minutes).
- Minuteurs : réveil à l'heure du prochain minuteur. Espaces d'exécution : surveillance seulement si un est ouvert.
- Higgsfield : interrupteur `higgsfield_actif` dans parametres_outils (éteint). Mettre 'true' pour rallumer.
- Interface : ReveilBackend retiré (inutile sur un serveur qui ne dort pas).

## Recensé, non modifié
- Rappels et dossiers du téléphone : déjà arrêtés (parties masquées).
- Relances proactives et audit des corrections : toutes les 6 heures.
- Interface, seulement pendant qu'un écran est ouvert : statuts des fichiers (3 s), dossiers (4 s), minuteurs (45 s).
- Services à confirmer avec Bourama : vultr-boites-docker, bambara-ecoute, bambara-bouche, montage-video.

## Reste à faire
- Vérifier dans les journaux en ligne que les vérifications ont disparu.
