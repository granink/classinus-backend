# Classement des modèles par spécialité (17/12/2026)

Demande de Bourama : classer les modèles par spécialité, seuls les forts dans chaque filtre, du plus fort au moins fort,
et changer l'ordre des filtres (Rapide au quotidien en premier).

## Fait (staging et main, 17/12, base de production comprise)
- Migration `migrations/2026_12_17_classement_specialites.sql` : colonne `rangs_specialites`, classement, ordre des filtres.
- Le serveur envoie les rangs ; le panneau trie par rang quand une spécialité est choisie.
- Verrouillés toujours en dessous des utilisables.
- Classement établi d'après les comparatifs de décembre 2026, complété par jugement (surtout « rapide »).

## Reste à faire
- Vérification par Bourama sur le site en ligne.
- Les modèles en vitrine (lib/modelesVitrine.ts, main du frontend) n'ont pas de classement par spécialité. Tous ont un groupe de puissance depuis le 17/12 (Sonar en Standard).
