-- Skills ajoutés depuis GitHub : on retient d'où ils viennent pour ne pas en créer une seconde copie.
alter table public.skills add column if not exists origine_github text;
create unique index if not exists skills_owner_origine_github
  on public.skills (owner_id, origine_github) where origine_github is not null;
