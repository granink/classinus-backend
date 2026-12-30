-- Documentation : formules LaTeX dans les réponses et réflexion mise en forme (fiche 1.3 et page reponses-et-fichiers-crees).
-- La fiche modifiée perd son vecteur pour être recalculée.
update public.documents set contenu = replace(contenu, 'Ces formats permettent de présenter une information de manière plus lisible qu''un simple paragraphe.', 'Ces formats permettent de présenter une information de manière plus lisible qu''un simple paragraphe.

Les formules mathématiques s''affichent correctement dans le texte, les organigrammes et diagrammes de séquence, les cartes mentales, les figures de géométrie, les graphiques, les cartes et les fiches de révision. La réflexion du modèle, quand elle est affichée, est elle aussi mise en forme.'), embedding = null
where nom = '1.3-classinus-formats-reponses-affichages.md' and position('Les formules mathématiques s''affichent correctement dans le texte, les organigrammes et diagrammes de séquence, les cartes mentales, les figures de géométrie, les graphiques, les cartes et les fiches de révision. La réflexion du modèle, quand elle est affichée, est elle aussi mise en forme.' in contenu) = 0;
update public.articles_blog set contenu_fr = replace(contenu_fr, 'L''interactivité dépend du composant utilisé.', 'L''interactivité dépend du composant utilisé.

Les formules mathématiques s''affichent correctement dans le texte, les organigrammes et diagrammes de séquence, les cartes mentales, les figures de géométrie, les graphiques, les cartes et les fiches de révision. La réflexion du modèle, quand elle est affichée, est elle aussi mise en forme.'), modifie_le = now()
where slug = 'reponses-et-fichiers-crees' and position('Les formules mathématiques s''affichent correctement dans le texte, les organigrammes et diagrammes de séquence, les cartes mentales, les figures de géométrie, les graphiques, les cartes et les fiches de révision. La réflexion du modèle, quand elle est affichée, est elle aussi mise en forme.' in contenu_fr) = 0;
update public.articles_blog set contenu_en = replace(contenu_en, 'Interactivity depends on the component used.', 'Interactivity depends on the component used.

Mathematical formulas are displayed properly in text, flowcharts and sequence diagrams, mind maps, geometric figures, charts, cards and revision cards. The model''s reasoning, when shown, is formatted too.'), modifie_le = now()
where slug = 'reponses-et-fichiers-crees' and position('Mathematical formulas are displayed properly in text, flowcharts and sequence diagrams, mind maps, geometric figures, charts, cards and revision cards. The model''s reasoning, when shown, is formatted too.' in contenu_en) = 0;
