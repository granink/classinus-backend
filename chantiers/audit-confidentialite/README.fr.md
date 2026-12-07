# Audit de confidentialité, points 14 à 16

[English version](README.md) · [Français]

Registre de chantier de la branche `fix/audit-confidentialite`. À supprimer de la branche avant sa fusion (règle de `CLAUDE.md`).

État au 7 décembre 2026.

## Fait sur cette branche

- Point 14, dépôt public : adresse e-mail et identifiant de compte du propriétaire retirés de deux migrations, d'un fichier de test et d'un commentaire ; un nom de compte Vercel retiré d'un commentaire de `api/main.py`. Test garde-fou dans `tests/test_audit_confidentialite.py`. Nouvelle section « Dépôt public » dans `docs/DONNEES_ET_SECURITE.fr.md`.
- Point 15, données envoyées aux fournisseurs d'IA : vérifié qu'aucun adaptateur n'envoie d'identifiant de compte ni d'adresse e-mail, et ajouté un test qui le garantit. Flux de données documentés dans `docs/DONNEES_ET_SECURITE.fr.md`.
- Point 16, suppression du compte : le vrai schéma de la base de production a été comparé à la purge (lecture seule). Deux tables manquaient à la purge et sont maintenant ajoutées : `contenus_par_matiere.enseignant_id` et `sauvegarde_avant_recuperation_20261115.user_id`. La liste d'accès aux modèles `acces_anticipe_modeles` est maintenant purgée par adresse e-mail, comme `deblocages_modeles`. Un test compare les migrations à la purge.

## Décisions gardées, avec leur raison

- Le texte envoyé aux fournisseurs n'est pas pseudonymisé : la conversation et la mémoire sont le produit.
- La purge reste étape par étape et en meilleur effort : une table en erreur ne doit pas bloquer la suppression du compte.
- `journal_actions` est gardé volontairement (sécurité).
- `signalements_bibliotheque.plaignant_email` n'est pas purgé : la colonne est obligatoire et les lignes sont des plaintes de droit d'auteur.

## En attente du propriétaire du projet

- Politique de confidentialité (table `contenu_legal`, clé `confidentialite`, modifiée à la main dans Supabase) : elle ne mentionne pas le journal des actions conservé. Phrase proposée : « Pour la sécurité, nous gardons un journal des actions sensibles. Quand un compte est supprimé, le journal n'est plus relié à lui, et la ligne de suppression garde l'adresse e-mail. »
- Rendre le dépôt privé ou le garder public.
- Réécrire l'historique Git pour retirer les anciennes valeurs, ou accepter qu'elles y restent.
- Âge des personnes qui utilisent le service, réglages chez les fournisseurs (pas d'entraînement, conservation, accords), fournisseurs listés dans la politique de confidentialité.
- Base de données : ajouter des liens `ON DELETE CASCADE` aux tables qui n'en ont pas rendrait la suppression atomique. Cela modifie la base de production, donc ce n'est pas fait ici.
- Les deux nouvelles tables purgées ne sont pas dans l'export des données (`exporter_mes_donnees`) : la première est vide, la seconde est une sauvegarde ponctuelle.
