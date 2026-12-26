-- Chartes de marque de la page « Documents » (26/12/2026) : plusieurs par compte, lues et écrites
-- directement par le frontend, protégées par RLS.
create table if not exists public.chartes_documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  nom text not null check (char_length(btrim(nom)) between 1 and 60),
  logo_url text check (logo_url is null or logo_url ~ '^https://'),
  couleur_principale text not null default '#1F3A5F' check (couleur_principale ~ '^#[0-9A-Fa-f]{6}$'),
  couleur_accent text not null default '#B8860B' check (couleur_accent ~ '^#[0-9A-Fa-f]{6}$'),
  police text not null default 'Calibri',
  created_at timestamptz not null default now()
);
create index if not exists chartes_documents_user_idx on public.chartes_documents (user_id, created_at);
alter table public.chartes_documents enable row level security;
drop policy if exists chartes_documents_proprietaire on public.chartes_documents;
create policy chartes_documents_proprietaire on public.chartes_documents
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));
revoke all on public.chartes_documents from anon;
grant select, insert, update, delete on public.chartes_documents to authenticated;
