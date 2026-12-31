-- Base de connaissance et Documentation : conversion en PDF et anciens formats Office (31/12/2026).
-- Rejouable : la phrase n'est ajoutée qu'une fois. L'index de la fiche est recalculé (embedding = null).

update public.documents
set contenu = replace(contenu,
      $a$Le thème, la mise en page et le déplacement d'éléments déjà présents sont plus limités.$a$,
      $b$Le thème, la mise en page et le déplacement d'éléments déjà présents sont plus limités.

Il peut aussi te donner le PDF d'un Word, d'un Excel ou d'un PowerPoint, y compris juste après l'avoir modifié. Les anciens formats (.doc, .xls, .ppt) sont acceptés : il les convertit au format récent avant de les modifier. La mise en page d'un fichier converti peut varier un peu, selon les polices.$b$),
    embedding = null
where nom = '1.5-classinus-sorties.md' and contenu not like '%il les convertit au format récent%';

update public.articles_blog
set contenu_fr = replace(contenu_fr,
      $a$Le thème, la mise en page et le déplacement d'éléments déjà présents sont plus limités.$a$,
      $b$Le thème, la mise en page et le déplacement d'éléments déjà présents sont plus limités.

Il peut aussi te donner le PDF d'un Word, d'un Excel ou d'un PowerPoint, y compris juste après l'avoir modifié. Les anciens formats (.doc, .xls, .ppt) sont acceptés : il les convertit au format récent avant de les modifier. La mise en page d'un fichier converti peut varier un peu, selon les polices.$b$),
    contenu_en = replace(contenu_en,
      $a$Theme, layout and moving existing elements are more limited.$a$,
      $b$Theme, layout and moving existing elements are more limited.

It can also give you the PDF of a Word, Excel or PowerPoint file, including right after editing it. Old formats (.doc, .xls, .ppt) are accepted: it converts them to the current format before editing them. The layout of a converted file may differ slightly, depending on the fonts.$b$),
    modifie_le = now()
where slug = 'reponses-et-fichiers-crees' and contenu_fr not like '%il les convertit au format récent%';
