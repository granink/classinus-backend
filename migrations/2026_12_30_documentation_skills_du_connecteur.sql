-- Connecteur Claude : la documentation dit quels skills officiels Claude voit (30/12/2026).
update public.documents set contenu = replace(contenu, $a$Claude peut lire les skills officiels de Classinus et tes propres skills, avec leurs fichiers, avant de créer un document ou une page.$a$, $b$Claude peut lire tes propres skills et les skills officiels utiles à Claude (Word, Excel, PowerPoint, PDF, création de skills), avec leurs fichiers, avant de créer un document.$b$), embedding = null
where nom = '11-connecter-claude.md' and contenu like '%' || $a$Claude peut lire les skills officiels de Classinus et tes propres skills, avec leurs fichiers, avant de créer un document ou une page.$a$ || '%';

update public.articles_blog set
  contenu_fr = replace(contenu_fr, $a$Claude peut lire les skills officiels de Classinus et tes propres skills, avec leurs fichiers, avant de créer un document ou une page.$a$, $b$Claude peut lire tes propres skills et les skills officiels utiles à Claude (Word, Excel, PowerPoint, PDF, création de skills), avec leurs fichiers, avant de créer un document.$b$),
  contenu_en = replace(contenu_en, $a$Claude can read the official Classinus skills and your own skills, with their files, before creating a document or a page.$a$, $b$Claude can read your own skills and the official skills that are useful to it (Word, Excel, PowerPoint, PDF, skill creation), with their files, before creating a document.$b$),
  modifie_le = now()
where slug = 'connecter-claude';
