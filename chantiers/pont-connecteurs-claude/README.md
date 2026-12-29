# Pont connecteurs vers Claude

Demande : tous les connecteurs de Classinus (personnalisés compris) utilisables depuis Claude, avec peu d'outils.
Les réglages se gèrent dans Classinus : autorisé, demander, refusé.

## Lots

1. Voir (`clovis_demander_outils`) : fait sur la branche, à tester.
2. Utiliser les outils autorisés, refuser les outils bloqués (`clovis_utiliser_outil`) : fait sur la branche, à tester.
3. Outils "demander" (`clovis_utiliser_outil_avec_accord`), avec confirmation de Claude : fait sur la branche, à tester.
4. Vérification générale : fait sur la branche.

## Lot 4, fait le 29/12

- Une seule règle lecture ou écriture pour tous les connecteurs (suppressions Vercel et Notion comprises), suivie par la
  conversation, la page des permissions et le pont.
- Google Drive et les outils de ressources Notion, GitHub et Drive ont leurs réglages.
- Un test échoue si un connecteur est ajouté sans réglages.

## À la mise en service (fusion dans main)

1. Supprimer ce dossier.
2. Appliquer migrations/2026_12_29_documentation_connecteurs_depuis_claude.sql sur Supabase (staging et prod).
3. Recalculer l'embedding de la fiche 11-connecter-claude.md.
