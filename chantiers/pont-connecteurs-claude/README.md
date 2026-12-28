# Pont connecteurs vers Claude

Demande : tous les connecteurs de Classinus (personnalisés compris) utilisables depuis Claude, avec peu d'outils.
Les réglages se gèrent dans Classinus : autorisé, demander, refusé.

## Lots

1. Voir (`clovis_demander_outils`) : fait sur la branche, à tester.
2. Utiliser les outils autorisés, refuser les outils bloqués.
3. Outils "demander" : second outil, avec confirmation de Claude.
4. Vérification générale : chaque connecteur dans la page des permissions, documentation, base de connaissances.

## Constaté pendant le lot 1, à traiter au lot 4

- La page des permissions classe en "lecture" des actions des applications à préfixe (ex. vercel_delete_project),
  alors que la conversation les traite comme des écritures (core/catalogue_permissions.py n'utilise que OUTILS_SENSIBLES).
  Un blocage de la catégorie "lecture" ne les bloque pas.
- Google Drive n'a pas de groupe de permissions (core/permissions_outils.py::_APPLI_PAR_PREFIXE).

## Avant fusion dans main

Supprimer ce dossier.
