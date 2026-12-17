# Chantier : parcours de démarrage (partie serveur)

Branche : `feat/parcours-demarrage`, la même que classinus-frontend. Notes complètes dans `chantiers/parcours-demarrage/README.md` du frontend.

## État

Fait : colonne `profiles.parcours_demarrage` (migration `2026_12_17_profiles_parcours_demarrage.sql`), état exposé par `/moi/statut` et écrit par `PATCH /api/profiles/me`, route `POST /api/parcours-demarrage/profil` qui écrit le prénom et les usages dans `vous/Profil`, consigne du prénom dans le sommaire de mémoire du chat, test `test_parcours_demarrage.py`.

## À faire avant la fusion

- Appliquer la migration sur Supabase AVANT de déployer ce backend (`/moi/statut` lit la colonne).
- Supprimer ce dossier de la branche avant la fusion, puis supprimer la branche.
