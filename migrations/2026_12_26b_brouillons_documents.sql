-- Brouillon (texte et réglages) des documents créés par Classinus, pour les modifier sans les refaire (26/12/2026).
-- Lu et écrit par le serveur seulement : RLS activée sans aucune politique.
create table if not exists public.brouillons_documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  url text not null,
  genre text not null check (genre in ('word', 'pdf', 'powerpoint')),
  source jsonb not null,
  created_at timestamptz not null default now(),
  unique (user_id, url)
);
alter table public.brouillons_documents enable row level security;
revoke all on public.brouillons_documents from anon, authenticated;
