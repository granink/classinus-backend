-- 22/12/2026, demande de Bourama : corriger proprement les alertes restantes de Supabase.
--
-- Les tables de sauvegarde (copies faites avant une reprise de donnees) n'avaient pas de cle
-- primaire, et celles du schema public gardaient tous les droits pour anon et authenticated
-- (la RLS les bloquait, mais un droit inutile reste un risque). Rien n'est supprime.
--
-- 1. Cle primaire : sur la colonne id quand ses valeurs sont uniques et non nulles, sinon sur
--    une colonne technique sauvegarde_pk (une sauvegarde de messages contient des id repetes).
-- 2. Droits : anon et authenticated perdent tout acces aux tables de sauvegarde du schema public.
-- 3. Schema sauvegarde : la RLS est activee sur ses tables (aucune politique, donc seul le serveur lit).
--
-- Le bloc est idempotent et ignore les tables absentes (staging n'a pas les memes sauvegardes).
do $$
declare
    nom text;
    ref regclass;
    total bigint;
    distincts bigint;
    nuls bigint;
    a_id boolean;
begin
    foreach nom in array array[
        'public.documents_sauvegarde_20260920',
        'public.documents_sauvegarde_20261204',
        'public.documents_sauvegarde_20261207',
        'public.articles_blog_sauvegarde_20261204',
        'public.articles_blog_sauvegarde_20261207',
        'public.sauvegarde_avant_recuperation_20261115',
        'public.sauvegarde_avant_recuperation_20261219',
        'sauvegarde.documents_2026_12_22',
        'sauvegarde.articles_blog_2026_12_22'
    ]
    loop
        ref := to_regclass(nom);
        if ref is null then
            continue;
        end if;

        if nom like 'public.%' then
            execute format('revoke all on table %s from anon, authenticated', ref);
        else
            execute format('alter table %s enable row level security', ref);
        end if;

        if exists (select 1 from pg_constraint where conrelid = ref and contype = 'p') then
            continue;
        end if;

        select exists (
            select 1 from pg_attribute
            where attrelid = ref and attname = 'id' and attnum > 0 and not attisdropped
        ) into a_id;

        if a_id then
            execute format('select count(*), count(distinct id), count(*) filter (where id is null) from %s', ref)
                into total, distincts, nuls;
        end if;

        if a_id and total = distincts and nuls = 0 then
            execute format('alter table %s add primary key (id)', ref);
        else
            execute format('alter table %s add column if not exists sauvegarde_pk bigint generated always as identity primary key', ref);
        end if;
    end loop;
end
$$;
