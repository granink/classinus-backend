-- 08/12/2026, demande de Bourama : pages publiques Découvrir, Documentation et News. Aucun texte ni image de ces
-- pages ne vit dans le code. Voir docs/PAGES_PUBLIQUES.md du dépôt frontend.

alter table public.articles_blog
  add column if not exists rubrique text not null default 'blog'
  constraint articles_blog_rubrique_check check (rubrique in ('blog', 'documentation', 'news'));

create index if not exists articles_blog_rubrique_idx on public.articles_blog (rubrique, publie_le desc);

create table if not exists public.pages_site (
  id uuid primary key default gen_random_uuid(),
  page text not null check (page in ('decouvrir', 'documentation', 'news', 'blog')),
  type text not null check (type in ('entete', 'bloc', 'libelle')),
  cle text not null check (cle ~ '^[a-z0-9][a-z0-9_-]*$' and char_length(cle) <= 60),
  ordre integer not null default 0,
  visible boolean not null default true,
  surtitre_fr text, surtitre_en text,
  titre_fr text, titre_en text,
  texte_fr text, texte_en text,
  image_url text, image_sombre_url text,
  image_alt_fr text, image_alt_en text,
  lien_url text, lien_libelle_fr text, lien_libelle_en text,
  modifie_le timestamptz not null default now(),
  unique (page, cle)
);

alter table public.pages_site enable row level security;
drop policy if exists pages_site_lecture_publique on public.pages_site;
create policy pages_site_lecture_publique on public.pages_site for select using (visible);

drop trigger if exists pages_site_modifie on public.pages_site;
create trigger pages_site_modifie before update on public.pages_site
  for each row execute function public.articles_blog_modifie();

-- Libellés : le nom de chaque page (navigation) et ses messages.
insert into public.pages_site (page, type, cle, titre_fr, titre_en, texte_fr, texte_en) values
  ('decouvrir','libelle','nom','Découvrir','Discover',null,null),
  ('documentation','libelle','nom','Documentation','Documentation',null,null),
  ('news','libelle','nom','News','News',null,null),
  ('blog','libelle','nom','Blog','Blog',null,null),
  ('decouvrir','libelle','seo','Découvrir Classinus : modèles d''IA, agents et applications connectées','Discover Classinus: AI models, agents and connected apps',
     'Découvre la plateforme qui donne accès aux grands modèles d''IA en Afrique : agents personnalisables, connecteurs MCP, recherche, création de documents et exécution de code.',
     'Discover the platform that gives access to the major AI models in Africa: customizable agents, MCP connectors, research, document creation and code execution.'),
  ('documentation','libelle','seo','Documentation | Classinus','Documentation | Classinus','Les guides complets pour utiliser Classinus.','The complete guides to using Classinus.'),
  ('news','libelle','seo','News | Classinus','News | Classinus','Les nouveautés de Classinus.','What is new in Classinus.'),
  ('decouvrir','libelle','sections','Explorer les fonctionnalités','Explore the features',null,null),
  ('decouvrir','libelle','facultatives','Outils facultatifs','Optional tools',
     'Ces outils sont facultatifs. Ils ne sont pas le cœur de Classinus, qui reste une plateforme d''accès aux grands modèles d''IA et à leurs outils.',
     'These tools are optional. They are not the core of Classinus, which remains a platform giving access to the major AI models and their tools.'),
  ('decouvrir','libelle','version_ia','la version texte de cette présentation','the plain-text version of this overview',
     'Tu utilises une IA pour te renseigner ? Elle peut lire','Using an AI assistant? It can read'),
  ('documentation','libelle','vide','La documentation arrive','The documentation is coming','Les premiers guides seront publiés ici.','The first guides will be published here.'),
  ('news','libelle','vide','Aucune nouveauté pour le moment','No news yet','Les prochaines annonces seront publiées ici.','Upcoming announcements will be published here.'),
  ('documentation','libelle','indisponible','La documentation n''est pas disponible pour l''instant','The documentation is not available right now','Réessaie dans un moment.','Try again in a moment.'),
  ('news','libelle','indisponible','Les nouveautés ne sont pas disponibles pour l''instant','The news is not available right now','Réessaie dans un moment.','Try again in a moment.'),
  ('documentation','libelle','retour','Retour à la documentation','Back to the documentation',null,null),
  ('news','libelle','retour','Retour aux news','Back to the news',null,null),
  ('documentation','libelle','dossier','Dans ce chapitre','In this chapter',null,null),
  ('news','libelle','dossier','Dans cette annonce','In this announcement',null,null),
  ('documentation','libelle','meme_dossier','Dans le même chapitre','In the same chapter',null,null),
  ('news','libelle','meme_dossier','Dans la même annonce','In the same announcement',null,null),
  ('documentation','libelle','voir_dossier','Voir tout le chapitre','See the whole chapter',null,null),
  ('news','libelle','voir_dossier','Voir toute l''annonce','See the whole announcement',null,null),
  ('documentation','libelle','autres','Autres chapitres','More chapters',null,null),
  ('news','libelle','autres','Autres nouveautés','More news',null,null),
  ('documentation','libelle','sommaire','Sommaire','Contents',null,null)
on conflict (page, cle) do nothing;

-- En-têtes (titre, texte, grande image à ajouter).
insert into public.pages_site (page, type, cle, surtitre_fr, surtitre_en, titre_fr, titre_en, texte_fr, texte_en, lien_url, lien_libelle_fr, lien_libelle_en) values
  ('decouvrir','entete','entete','Découvrir','Discover','Découvrir Classinus','Discover Classinus',
     'Une intelligence artificielle qui donne accès à plusieurs grands modèles d''IA en Afrique, avec des outils pour répondre, rechercher, créer et programmer.',
     'An artificial intelligence that gives access to several major AI models in Africa, with tools to answer, research, create and code.',
     '/', 'Essayer Classinus', 'Try Classinus'),
  ('documentation','entete','entete',null,null,'Documentation','Documentation',
     'Tout ce que Classinus sait faire, expliqué en détail.','Everything Classinus can do, explained in detail.', null,null,null),
  ('news','entete','entete',null,null,'News','News',
     'Les nouveaux modèles, les nouvelles fonctions et les changements de Classinus.','New models, new features and changes in Classinus.', null,null,null)
on conflict (page, cle) do nothing;

-- Blocs de la vitrine Découvrir (une image par bloc, à ajouter depuis /admin/pages).
insert into public.pages_site (page, type, cle, ordre, titre_fr, titre_en, texte_fr, texte_en, lien_url, lien_libelle_fr, lien_libelle_en) values
  ('decouvrir','bloc','modeles',1,'Plusieurs modèles d''IA, au même endroit','Several AI models in one place',
     'Choisis le modèle qui convient à ta demande, directement dans la conversation.','Pick the model that suits your request, right in the conversation.',
     '/decouvrir/classinus/modeles','Voir les modèles','See the models'),
  ('decouvrir','bloc','fichiers',2,'Travaille sur tes fichiers','Work on your files',
     'Joins des images, des documents, de l''audio, de la vidéo ou un ZIP et pose tes questions dessus.','Attach images, documents, audio, video or a ZIP and ask questions about them.',
     '/decouvrir/classinus/fichiers','Voir les formats','See the formats'),
  ('decouvrir','bloc','creer',3,'Crée et programme','Create and code',
     'Documents, graphiques, diagrammes et code Python exécuté directement dans la conversation.','Documents, charts, diagrams and Python code run right in the conversation.',
     '/decouvrir/classinus/reponses','Voir ce que Classinus crée','See what Classinus creates'),
  ('decouvrir','bloc','connecter',4,'Connecte tes applications','Connect your apps',
     'Classinus travaille avec les contenus et les fonctions des applications que tu connectes.','Classinus works with the content and features of the apps you connect.',
     '/decouvrir/perso/appli-mcp','Voir les connexions','See the connections'),
  ('decouvrir','bloc','documentation',5,'Envie du détail ?','Want the details?',
     'La documentation explique chaque fonction de Classinus.','The documentation explains every Classinus feature.',
     '/documentation','Lire la documentation','Read the documentation')
on conflict (page, cle) do nothing;
