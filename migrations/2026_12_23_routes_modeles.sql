-- Route de chaque modele (23/12/2026, demande de Bourama), voir core/routes_llm.py.
-- routes_llm : les passerelles et le reglage general (par_defaut, une seule ligne ou aucune).
-- modeles_llm.route : le choix pour un modele, vide pour suivre le reglage general.
-- modeles_llm.noms_routes : nom du modele chez une route quand il differe du nom OpenRouter.

create table if not exists public.routes_llm (
    cle text primary key,
    adresse text,
    variable_cle text,
    par_defaut boolean not null default false
);

create unique index if not exists routes_llm_un_seul_defaut on public.routes_llm (par_defaut) where par_defaut;

-- Reserve au proprietaire et au serveur : aucune politique, aucun acces public.
alter table public.routes_llm enable row level security;
revoke all on table public.routes_llm from anon, authenticated;

alter table public.modeles_llm add column if not exists route text;
alter table public.modeles_llm add column if not exists noms_routes jsonb;

insert into public.routes_llm (cle, adresse, variable_cle) values
    ('promptix', 'https://promptix.tn/api/v1', 'PROMPTIX_API_KEY'),
    ('openrouter', null, null),
    ('directe', null, null)
on conflict (cle) do nothing;
