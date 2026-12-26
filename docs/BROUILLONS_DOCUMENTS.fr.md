# Modifier un document créé par Classinus

[English version](BROUILLONS_DOCUMENTS.md) · **Version française**

Chaque Word, PDF et PowerPoint généré par Classinus garde son brouillon (texte et style) dans la table privée `brouillons_documents`. Pour changer le fichier, le modèle retouche le brouillon avec `modifier_document_conversation` (`voir_brouillon`, puis les actions `brouillon_*`) et le serveur refabrique le fichier avec la même mise en page. Le fichier d'origine n'est jamais touché. Le code est dans `core/brouillons_documents.py`.

- Changements possibles : remplacer, ajouter, supprimer ou déplacer un passage ou une section ; modifier, ajouter, supprimer ou déplacer une diapositive ; changer le titre, les couleurs, la police et les autres réglages de style.
- Chaque version proposée à la création a son propre brouillon.
- Sans brouillon : les fichiers créés avant le 26 décembre 2026, les fichiers joints, les fichiers retouchés à la main (y compris depuis l'aperçu), les classeurs Excel, les longs documents (`generer_document_long`) et les présentations faites sur le modèle d'une personne. Ils se modifient avec les opérations sur fichier, comme avant.
- Les brouillons sont inclus dans l'export des données et supprimés avec le compte.
