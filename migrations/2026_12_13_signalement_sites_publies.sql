/* Signalement d'un site partagé par lien (13/12/2026). */
alter table public.signalements_bibliotheque
    add column if not exists partage_visuel_id text references public.partages_visuels(id) on delete cascade;
create index if not exists signalements_bibliotheque_partage_visuel_id_idx
    on public.signalements_bibliotheque (partage_visuel_id) where partage_visuel_id is not null;
