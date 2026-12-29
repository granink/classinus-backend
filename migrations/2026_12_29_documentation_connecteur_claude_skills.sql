-- Documentation : adresse du connecteur et skills depuis Claude (fiche 11 et page connecter-claude).
update public.documents set contenu = replace(contenu, 'https://api.classinus.com/mcp/espace', 'https://mcp.classinus.com/mcp')
where nom = '11-connecter-claude.md';

update public.documents set contenu = contenu || $t$

## Skills et outils depuis Claude

Claude peut lire les skills officiels de Classinus et tes propres skills, avec leurs fichiers, avant de créer un document ou une page. Il peut aussi créer et modifier tes skills, chercher des skills publics et en publier, gérer le catalogue public, chercher et lire des vidéos, lire un fichier à partir de son lien, faire un calcul symbolique et générer un site en zip.

La mémoire de Classinus et la discussion avec Classinus ne sont pas disponibles depuis Claude.

Si les noms ou la liste des outils te semblent anciens, déconnecte puis reconnecte le connecteur, et choisis de nouveau tes autorisations.$t$
where nom = '11-connecter-claude.md' and contenu not like '%## Skills et outils depuis Claude%';

update public.articles_blog set
  contenu_fr = replace(contenu_fr, 'https://api.classinus.com/mcp/espace', 'https://mcp.classinus.com/mcp'),
  contenu_en = replace(contenu_en, 'https://api.classinus.com/mcp/espace', 'https://mcp.classinus.com/mcp'),
  modifie_le = now()
where slug = 'connecter-claude';

update public.articles_blog set contenu_fr = contenu_fr || $t$

## Skills et outils depuis Claude

Claude peut lire les skills officiels de Classinus et tes propres skills, avec leurs fichiers, avant de créer un document ou une page. Il peut aussi créer et modifier tes skills, chercher des skills publics et en publier, gérer le catalogue public, chercher et lire des vidéos, lire un fichier à partir de son lien, faire un calcul symbolique et générer un site en zip.

La mémoire de Classinus et la discussion avec Classinus ne sont pas disponibles depuis Claude.

Si les noms ou la liste des outils te semblent anciens, déconnecte puis reconnecte le connecteur, et choisis de nouveau tes autorisations.$t$, modifie_le = now()
where slug = 'connecter-claude' and contenu_fr not like '%## Skills et outils depuis Claude%';

update public.articles_blog set contenu_en = contenu_en || $t$

## Skills and tools from Claude

Claude can read the official Classinus skills and your own skills, with their files, before creating a document or a page. It can also create and edit your skills, search and publish public skills, manage the public catalog, search and watch videos, read a file from its link, do a symbolic calculation and generate a website as a zip.

Classinus memory and chatting with Classinus are not available from Claude.

If the tool names or list look outdated, disconnect and reconnect the connector, then choose your permissions again.$t$, modifie_le = now()
where slug = 'connecter-claude' and contenu_en not like '%## Skills and tools from Claude%';

-- La fiche a changé : son vecteur de recherche est recalculé en arrière-plan.
update public.documents set embedding = null where nom = '11-connecter-claude.md';
