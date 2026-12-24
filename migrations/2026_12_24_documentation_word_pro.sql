-- Documentation du Word professionnel : fiche 1.5 et page reponses-et-fichiers-crees.
UPDATE documents SET contenu = replace(contenu, 'Certains documents PDF peuvent également être accompagnés d’un aperçu.',
$t$Certains documents PDF peuvent également être accompagnés d’un aperçu.

Les documents Word ont une page de garde composée, des colonnes de tableau ajustées à leur contenu et, pour les documents courts, un sommaire sur la même page que le début du texte. Classinus peut y placer de vrais graphiques Word (colonnes, barres, courbe ou camembert), modifiables dans Word et accompagnés d’une légende numérotée. Sur demande, il utilise un modèle « rapport » avec une couverture en aplat de couleur.$t$), embedding = NULL
WHERE nom = '1.5-classinus-sorties.md' AND contenu NOT LIKE '%modèle « rapport »%';

UPDATE articles_blog SET contenu_fr = replace(contenu_fr, 'et des modèles 3D au format GLB.',
$t$et des modèles 3D au format GLB.

Les documents Word ont une page de garde composée, des colonnes de tableau ajustées à leur contenu et, pour les documents courts, un sommaire sur la même page que le début du texte. Classinus peut y placer de vrais graphiques Word (colonnes, barres, courbe ou camembert), modifiables dans Word et accompagnés d'une légende numérotée. Sur demande, il utilise un modèle « rapport » avec une couverture en aplat de couleur.$t$),
contenu_en = replace(contenu_en, 'and 3D models in GLB format.',
$t$and 3D models in GLB format.

Word documents have a designed cover page, table columns sized to their content and, for short documents, a table of contents on the same page as the start of the text. Classinus can add real Word charts (column, bar, line or pie), editable in Word and with a numbered caption. On request, it uses a “report” template with a solid color cover.$t$), modifie_le = now()
WHERE slug = 'reponses-et-fichiers-crees' AND contenu_fr NOT LIKE '%modèle « rapport »%';
