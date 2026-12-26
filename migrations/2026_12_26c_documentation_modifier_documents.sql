-- Documentation : Classinus modifie les documents qu'il a créés (fiche 1.5 et page reponses-et-fichiers-crees).
UPDATE documents SET contenu = replace(contenu, 'Certains documents PDF peuvent également être accompagnés d’un aperçu.',
$t$Certains documents PDF peuvent également être accompagnés d’un aperçu.

Vous pouvez demander à Classinus de modifier un document Word, PDF ou PowerPoint qu'il a créé : déplacer, ajouter ou supprimer une partie, changer un titre, les couleurs ou la police. Il garde la même mise en page et l'ancien fichier reste intact. Cela ne vaut pas pour les longs documents, les fichiers que vous avez retouchés vous-même ni ceux créés avant le 26 décembre 2026, qui se modifient avec des retouches plus limitées.$t$), embedding = NULL
WHERE nom = '1.5-classinus-sorties.md' AND contenu NOT LIKE '%qu''il a créé : déplacer%';

UPDATE articles_blog SET contenu_fr = replace(contenu_fr, 'et des modèles 3D au format GLB.',
$t$et des modèles 3D au format GLB.

Vous pouvez demander à Classinus de modifier un document Word, PDF ou PowerPoint qu'il a créé : déplacer, ajouter ou supprimer une partie, changer un titre, les couleurs ou la police. Il garde la même mise en page et l'ancien fichier reste intact. Cela ne vaut pas pour les longs documents, les fichiers que vous avez retouchés vous-même ni ceux créés avant le 26 décembre 2026, qui se modifient avec des retouches plus limitées.$t$),
contenu_en = replace(contenu_en, 'and 3D models in GLB format.',
$t$and 3D models in GLB format.

You can ask Classinus to change a Word, PDF or PowerPoint document it created: move, add or delete a part, change a title, the colours or the font. It keeps the same layout and the old file stays untouched. This does not apply to long documents, files you edited yourself or files created before 26 December 2026, which are changed with more limited edits.$t$), modifie_le = now()
WHERE slug = 'reponses-et-fichiers-crees' AND contenu_fr NOT LIKE '%qu''il a créé : déplacer%';
