-- Skills : troisième réglage "seulement à la demande" (31/12/2026). Rejouable.
alter table public.skills add column if not exists sur_demande boolean not null default false;
