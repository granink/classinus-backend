-- 18/12/2026, demande de Bourama : messages des visiteurs des sites publiés, et images des sites stockées à part.
create table if not exists public.site_messages (
  id bigint generated always as identity primary key,
  partage_id text not null references public.partages_visuels(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  champs jsonb not null,
  empreinte text not null,
  cree_a timestamptz not null default now(),
  lu_a timestamptz
);
create index if not exists site_messages_partage_idx on public.site_messages (partage_id, cree_a desc);
create index if not exists site_messages_user_idx on public.site_messages (user_id);
alter table public.site_messages enable row level security;
revoke all on public.site_messages from anon, authenticated;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('sites-publies', 'sites-publies', true, 2000000, array['image/webp','image/jpeg','image/png','image/gif'])
on conflict (id) do nothing;
