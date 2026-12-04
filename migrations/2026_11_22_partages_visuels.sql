/*
  Classinus : partage par lien d'un widget, d'une animation ou d'un dessin svg du chat (22/11/2026, demande de Bourama).

  partages_visuels : une ligne par visuel partagé. Le lien public est l'identifiant lui même (22 caractères
    tirés au hasard, impossibles à deviner). Le code du visuel est copié au moment du partage : modifier ou
    supprimer ensuite la conversation ne change pas ce que voit la personne qui ouvre le lien.
  empreinte : signature du code, pour qu'un second clic sur Partager rende le même lien au lieu d'en créer un autre.
  retire_a : renseigné quand le propriétaire arrête le partage, le lien cesse alors de fonctionner.

  La table suit le compte avec ON DELETE CASCADE (suppression du compte) et a la sécurité par ligne activée sans
  règle : seul le backend (clé secrète) y accède, y compris pour la lecture publique du lien.
*/

create table if not exists public.partages_visuels (
  id text primary key check (id ~ '^[A-Za-z0-9_-]{22}$'),
  user_id uuid not null references auth.users(id) on delete cascade,
  type text not null check (type in ('widget', 'animation', 'svg')),
  titre text check (titre is null or char_length(titre) <= 120),
  code text not null check (char_length(code) between 1 and 400000),
  empreinte text not null check (empreinte ~ '^[0-9a-f]{64}$'),
  cree_a timestamptz not null default now(),
  retire_a timestamptz
);

create index if not exists idx_partages_visuels_user on public.partages_visuels (user_id, cree_a desc);

create unique index if not exists idx_partages_visuels_actif_unique
  on public.partages_visuels (user_id, type, empreinte)
  where retire_a is null;

alter table public.partages_visuels enable row level security;
