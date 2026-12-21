/*
  Classinus : Mes modeles (21/12/2026, demande de Bourama).
  Les modeles Word, PowerPoint et Excel que la personne fournit pour que ses documents reprennent sa charte.

  - Le fichier vit dans R2 (bucket logique "modeles-utilisateur"), seul son chemin est garde ici.
  - analyse_fichier : ce que Classinus a compris du modele (styles, polices, couleurs, mises en page...), calcule a l'ajout.
  - par_defaut : au plus un modele par personne et par format (index unique partiel).
  - usage_auto : si vrai, le modele par defaut est utilise sans que la personne le demande (valeur de depart : faux).
  - RLS activee sans policy : seul le service role (le backend) y accede, comme les autres tables de fichiers.
  - ON DELETE CASCADE vers auth.users, et la table est aussi dans core/purge_compte.py et l'export des donnees.
*/

create table if not exists public.modeles_utilisateur (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  nom text not null check (char_length(nom) between 1 and 120),
  format text not null check (format in ('word', 'powerpoint', 'excel')),
  nom_fichier text not null,
  extension text not null,
  type_mime text,
  taille_octets bigint not null check (taille_octets >= 0),
  chemin_stockage text not null,
  par_defaut boolean not null default false,
  usage_auto boolean not null default false,
  analyse_fichier jsonb not null default '{}'::jsonb,
  version_analyse integer not null default 1,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index if not exists modeles_utilisateur_user_format_idx
  on public.modeles_utilisateur (user_id, format, created_at desc);

create unique index if not exists modeles_utilisateur_un_defaut_par_format
  on public.modeles_utilisateur (user_id, format) where par_defaut;

alter table public.modeles_utilisateur enable row level security;

comment on table public.modeles_utilisateur is
  'Modeles Word, PowerPoint et Excel fournis par la personne (fichier dans R2, analyse en jsonb). Un seul par_defaut par personne et par format.';
