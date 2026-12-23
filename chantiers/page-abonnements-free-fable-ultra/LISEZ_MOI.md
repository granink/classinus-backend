# Page des abonnements : colonne Free, Fable 5.2 réservé à Ultra, recherche approfondie (17/12/2026)

Demande de Bourama : aligner la page des abonnements sur le panneau des modèles, ajouter les avantages récents de Classinus,
ajouter une colonne Free au tableau, réserver Claude Fable 5.2 à Ultra, ranger Sonar en Standard et rendre les modèles
en vitrine cliquables.

## Fait
- Migration `migrations/2026_12_17_free_fable_ultra_recherche_approfondie.sql` : colonne `modeles_llm.abonnement_min`
  (Fable 5.2 : `ultra`), colonnes du tableau (`attente_comp_colonnes`), lignes réécrites, textes des cartes.
- Serveur (`core/fournisseurs_llm.py`) : un modèle avec `abonnement_min` n'est ouvert qu'à cet abonnement ou au-dessus.
  Il reste visible grisé avec le verrou pour les autres, et le serveur refuse de l'envoyer. Test : `test_abonnement_min_modele.py`.
- Textes de la page (`core/liste_attente.py`) : repères `{modeles:groupe_<n>_standard}` et `{modeles:reserve_<abonnement>}`.
- Frontend : le tableau lit ses colonnes dans Supabase (Free n'a pas de carte, seulement sa colonne). Sonar passe en
  Standard. Un modèle en vitrine se choisit au clic dans le panneau du haut, s'affiche en haut avec un verrou, et aucune
  question ne part tant qu'il est choisi (`lib/modeleVitrineChoisi.ts`).

## Ordre d'application
1. Pousser le serveur et le frontend sur main.
2. Appliquer la migration sur Supabase (production, puis staging). Avant le déploiement du frontend, l'ancien tableau
   ignorerait les lignes à quatre valeurs : appliquer la migration seulement après.

## Reste à faire
- Limite mensuelle de la recherche approfondie : la page annonce 2 par mois en Free, augmentée en Pro, illimitée en Max
  et Ultra, mais aucun compteur n'existe encore côté serveur. À construire (compteur par personne et par mois, limite
  par abonnement dans Supabase). Le nombre exact pour Pro reste à fixer.
- Valeurs de la colonne Free : reprises de Pro pour tout ce qui n'a pas été précisé (voir la migration). À vérifier.
