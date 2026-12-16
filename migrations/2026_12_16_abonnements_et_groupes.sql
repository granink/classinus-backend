/*
  Abonnements et classement des modeles par groupe (16/12/2026, demande de Bourama).
  ETAPE 1 SUR 3, sans danger pour le serveur deja en ligne : on ajoute seulement, rien n'est retire.

  Avant : un modele portait un nom de palier (essentiel, pro, premium, max, ultra) et un niveau (1 a 5), en plus
  de son groupe (1 a 5). Ces trois etiquettes disaient la meme chose, et les mots pro, max et ultra se
  confondaient avec les abonnements de la page Abonnements.
  Apres : un modele n'a plus que son groupe (1 Elite, 2 Puissant, 3 Avance, 4 Standard, 5 Basique, noms dans
  textes_modeles_llm, cles puissance_groupe_<n>). Les abonnements sont Free, Pro, Max et Ultra, et chacun donne
  le groupe le plus puissant qu'il ouvre ; il ouvre aussi tous les groupes plus legers.

  Ordre des 3 etapes :
    1. Ce fichier : table abonnements, unicite (distributeur, groupe), nom du palier Free.
    2. 2026_12_16_textes_reperes_par_groupe.sql, APRES le deploiement du nouveau serveur.
    3. 2026_12_16_retrait_palier_niveau_modeles.sql, quand l'etape 2 est verifiee.
  Relancer ce fichier est sans danger (mises a jour sur conflit).
*/

create table if not exists public.abonnements (
  cle text primary key check (cle ~ '^[a-z0-9_]{1,40}$'),
  ordre integer not null unique,
  groupe_max smallint not null check (groupe_max between 1 and 5),
  actif boolean not null default true,
  updated_at timestamptz not null default now()
);

alter table public.abonnements enable row level security;

comment on table public.abonnements is
  'FR : les abonnements (Free, Pro, Max, Ultra), du plus bas au plus haut (ordre). groupe_max est le groupe de modeles le plus puissant que l''abonnement ouvre (1 Elite a 5 Basique) ; il ouvre aussi les groupes plus legers. Lu par le backend (cache environ 1 minute). EN: the plans (Free, Pro, Max, Ultra), lowest to highest (ordre). groupe_max is the most powerful model group the plan opens (1 Elite to 5 Basic); it also opens the lighter groups. Read by the backend (about 1 minute cache).';

insert into public.abonnements (cle, ordre, groupe_max, actif) values
  ('free', 1, 5, true),
  ('pro', 2, 2, true),
  ('max', 3, 1, true),
  ('ultra', 4, 1, true)
on conflict (cle) do update
  set ordre = excluded.ordre, groupe_max = excluded.groupe_max, actif = excluded.actif, updated_at = now();

/* Un seul modele par fournisseur et par groupe : c'est la nouvelle cle de classement. */
create unique index if not exists modeles_llm_distributeur_groupe_key
  on public.modeles_llm (distributeur, groupe);

/* Nom affiche de l'abonnement Free, dans le bouton profil (remplace palier_nom_essentiel, retire a l'etape 2). */
insert into public.textes_modeles_llm (cle, langue, texte) values
  ('palier_nom_free', 'fr', 'Free'),
  ('palier_nom_free', 'en', 'Free')
on conflict (cle, langue) do update set texte = excluded.texte, updated_at = now();
