/*
  Mots des ecrans de Classinus affiches dans un client externe (carte PowerPoint, 29/12/2026).
  Changer un mot se fait ici, sans toucher au code. Relancer ce fichier est sans danger.
*/

create table if not exists public.textes_ecrans (
  cle text not null,
  langue text not null check (langue in ('fr', 'en')),
  texte text not null,
  updated_at timestamptz not null default now(),
  primary key (cle, langue)
);

-- Lecture par le serveur seulement.
alter table public.textes_ecrans enable row level security;

insert into public.textes_ecrans (cle, langue, texte) values
  ('precedente', 'fr', 'Diapositive précédente'),
  ('precedente', 'en', 'Previous slide'),
  ('suivante', 'fr', 'Diapositive suivante'),
  ('suivante', 'en', 'Next slide'),
  ('afficher_miniatures', 'fr', 'Afficher les miniatures'),
  ('afficher_miniatures', 'en', 'Show thumbnails'),
  ('masquer_miniatures', 'fr', 'Masquer les miniatures'),
  ('masquer_miniatures', 'en', 'Hide thumbnails'),
  ('presenter', 'fr', 'Présenter'),
  ('presenter', 'en', 'Present'),
  ('partager', 'fr', 'Partager'),
  ('partager', 'en', 'Share'),
  ('lien_copie', 'fr', 'Lien copié'),
  ('lien_copie', 'en', 'Link copied'),
  ('telecharger', 'fr', 'Télécharger'),
  ('telecharger', 'en', 'Download'),
  ('plein_ecran', 'fr', 'Plein écran'),
  ('plein_ecran', 'en', 'Full screen'),
  ('quitter_plein_ecran', 'fr', 'Quitter le plein écran'),
  ('quitter_plein_ecran', 'en', 'Exit full screen'),
  ('indisponible', 'fr', 'Aperçu indisponible pour le moment'),
  ('indisponible', 'en', 'Preview unavailable right now')
on conflict (cle, langue) do nothing;
