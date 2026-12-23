-- 22/12/2026, lot H de Bourama (alertes de performance de Supabase).
--
-- 1. Sept politiques RLS appelaient auth.uid() pour chaque ligne lue. Avec (select auth.uid()),
--    Postgres le calcule une seule fois par requete. Le sens des politiques ne change pas,
--    ALTER POLICY garde les roles et le type de commande.
-- 2. Les cles etrangeres sans index obligent Postgres a lire toute la table quand on supprime
--    ou modifie la ligne parent (suppression de compte comprise). Le bloc ci-dessous cree
--    l'index manquant de chaque cle etrangere du schema public. Il est idempotent : il ne cree
--    rien quand un index couvre deja les colonnes de la cle.

alter policy "Utilisateurs voient leurs propres abonnements" on public.abonnements_push
    using ((select auth.uid()) = user_id);

alter policy "feedback_insert_soi_meme" on public.feedback_messages
    with check ((select auth.uid()) = user_id);

alter policy "feedback_lecture_par_createur" on public.feedback_messages
    using (agent_id in (select agents.id from public.agents where agents.owner_id = (select auth.uid())));

alter policy "Utilisateurs voient leurs propres rappels" on public.rappels
    using ((select auth.uid()) = user_id);

alter policy "autorisations_outils_delete_own" on public.autorisations_outils
    using ((select auth.uid()) = user_id);

alter policy "autorisations_outils_insert_own" on public.autorisations_outils
    with check ((select auth.uid()) = user_id);

alter policy "autorisations_outils_select_own" on public.autorisations_outils
    using ((select auth.uid()) = user_id);

do $$
declare
    fk record;
    colonnes text;
begin
    for fk in
        select c.oid as id, c.conname, c.conrelid, c.conkey,
               c.conrelid::regclass as table_cible
        from pg_constraint c
        join pg_namespace n on n.oid = c.connamespace
        where c.contype = 'f'
          and n.nspname = 'public'
          and not exists (
              select 1
              from pg_index i
              where i.indrelid = c.conrelid
                and i.indisvalid
                and i.indpred is null
                and (string_to_array(i.indkey::text, ' ')::int2[])[1:cardinality(c.conkey)] = c.conkey
          )
    loop
        select string_agg(quote_ident(a.attname), ', ' order by k.ord)
          into colonnes
        from unnest(fk.conkey) with ordinality as k(attnum, ord)
        join pg_attribute a on a.attrelid = fk.conrelid and a.attnum = k.attnum;

        execute format(
            'create index if not exists %I on %s (%s)',
            left('idx_' || fk.conname, 63), fk.table_cible, colonnes
        );
    end loop;
end
$$;
