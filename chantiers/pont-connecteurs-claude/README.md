# Pont connecteurs vers Claude

Demande : tous les connecteurs de Classinus (personnalisés compris) utilisables depuis Claude, avec peu d'outils.
Les réglages se gèrent dans Classinus : autorisé, demander, refusé.

## Lots

1. Voir (`clovis_demander_outils`) : fait sur la branche, à tester.
2. Utiliser les outils autorisés, refuser les outils bloqués (`clovis_utiliser_outil`) : fait sur la branche, à tester.
3. Outils "demander" (`clovis_utiliser_outil_avec_accord`), avec confirmation de Claude : fait sur la branche, à tester.
4. Vérification générale : chaque connecteur dans la page des permissions, documentation, base de connaissances.

## Constaté pendant le lot 1, à traiter au lot 4

- La page des permissions classe en "lecture" des actions des applications à préfixe (ex. vercel_delete_project),
  alors que la conversation les traite comme des écritures (core/catalogue_permissions.py n'utilise que OUTILS_SENSIBLES).
  Un blocage de la catégorie "lecture" ne les bloque pas.
- Google Drive n'a pas de groupe de permissions (core/permissions_outils.py::_APPLI_PAR_PREFIXE).

## Constaté pendant le lot 2, à traiter au lot 4

- Des écritures et suppressions Notion (ex. notion-delete-pages) ne sont pas dans OUTILS_SENSIBLES : elles sont
  classées "lecture" et s'exécutent sans confirmation, dans la conversation comme depuis Claude. La règle à poser
  doit être généraliste : tout outil de connecteur non reconnu en lecture est une écriture.

## Traité pendant le lot 2

- Le pont n'exécute rien quand les réglages sont illisibles (la conversation, elle, retombe sur les défauts).

## Avant fusion dans main

Supprimer ce dossier.
