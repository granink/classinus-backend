-- 21/12/2026, demande de Bourama (Paramètres, lot E) : appareils connectés, déconnexion d'un appareil,
-- et notifications par catégorie.
--
-- 1. Sessions : Supabase garde les connexions dans auth.sessions, que le navigateur ne peut pas lire.
--    Deux fonctions, réservées au serveur (service_role), les lisent et en révoquent une pour UN utilisateur.
--    L'adresse IP n'est volontairement pas renvoyée : le nom de l'appareil et la dernière activité suffisent.
--    Supprimer une session supprime aussi ses jetons de rafraîchissement : l'appareil est déconnecté.
-- 2. Notifications : une colonne pour les catégories que l'utilisateur a coupées ou gardées.
--    Les relances gardent leur colonne existante (notifications_proactives_actives).

alter table public.profiles
    add column if not exists notifications_categories jsonb not null default '{}'::jsonb;

create or replace function public.lister_sessions_utilisateur(p_user_id uuid)
returns table (id uuid, cree_le timestamptz, actif_le timestamptz, user_agent text)
language sql
stable
security definer
set search_path = ''
as $$
    select
        s.id,
        s.created_at,
        coalesce(s.refreshed_at::timestamptz, s.updated_at, s.created_at),
        s.user_agent
    from auth.sessions s
    where s.user_id = p_user_id
      and (s.not_after is null or s.not_after > now())
    order by 3 desc;
$$;

create or replace function public.revoquer_session_utilisateur(p_user_id uuid, p_session_id uuid)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
    supprimees integer;
begin
    delete from auth.sessions where id = p_session_id and user_id = p_user_id;
    get diagnostics supprimees = row_count;
    return supprimees > 0;
end;
$$;

revoke all on function public.lister_sessions_utilisateur(uuid) from public, anon, authenticated;
revoke all on function public.revoquer_session_utilisateur(uuid, uuid) from public, anon, authenticated;
grant execute on function public.lister_sessions_utilisateur(uuid) to service_role;
grant execute on function public.revoquer_session_utilisateur(uuid, uuid) to service_role;
