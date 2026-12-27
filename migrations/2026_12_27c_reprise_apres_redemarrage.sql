/*
  Classinus : rien n'est perdu quand le serveur redémarre.

  higgsfield_generations.sauvegarde_demarree_a : une sauvegarde commencée puis coupée est reprise.
  higgsfield_rendre_usage : rend l'essai du jour quand le lancement échoue.
  travaux_a_reprendre : recherches approfondies réservées, rendus vidéo et imports en cours.

  RLS activée sans policy : seul le backend y accède.
*/
alter table public.higgsfield_generations add column if not exists sauvegarde_demarree_a timestamptz;

create or replace function public.higgsfield_rendre_usage(p_user uuid, p_genre text)
returns void
language sql
security definer
set search_path = public
as $$
  update public.higgsfield_usage set nombre = nombre - 1
  where user_id = p_user and genre = p_genre and jour = (now() at time zone 'utc')::date and nombre > 0;
$$;

revoke all on function public.higgsfield_rendre_usage(uuid, text) from public, anon, authenticated;

create table if not exists public.travaux_a_reprendre (
  id uuid primary key,
  genre text not null check (genre in ('recherche', 'rendu_video', 'import_ia')),
  user_id uuid not null references auth.users(id) on delete cascade,
  parametres jsonb not null default '{}'::jsonb,
  reprises integer not null default 0,
  cree_a timestamptz not null default now()
);

create index if not exists travaux_a_reprendre_genre_idx on public.travaux_a_reprendre (genre, user_id);

alter table public.travaux_a_reprendre enable row level security;
