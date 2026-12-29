-- Connecteurs MCP proposés à tous par Classinus : une ligne = une adresse (29/12/2026, demande de Bourama).
-- Ajouter un connecteur : insert into public.connecteurs_plateforme (url) values ('https://...');
-- Le nom est facultatif (déduit de l'adresse). RLS sans règle : accès réservé au serveur.
create table if not exists public.connecteurs_plateforme (
  id uuid primary key default gen_random_uuid(),
  url text not null unique check (url like 'https://%'),
  nom text,
  actif boolean not null default true,
  created_at timestamptz not null default now()
);
alter table public.connecteurs_plateforme enable row level security;
revoke all on public.connecteurs_plateforme from anon, authenticated;
