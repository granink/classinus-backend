-- Fichiers qu'une personne peut effacer avec une conversation.
-- Un fichier n'est proposé que s'il appartient à la personne, vient de ce fil
-- et n'est repris nulle part ailleurs (autre conversation, partage, bibliothèque).
create or replace function public.fichiers_d_un_fil(p_user uuid, p_agent text, p_fil text)
returns table (chemin text, nom text, fichier_id uuid)
language sql stable set search_path = public as $$
  with fil as (
    select id, role, coalesce(content, '') || ' ' || coalesce(meta::text, '') as texte
    from historique_conversations
    where user_id = p_user and agent_id = p_agent
      and (case when p_fil = 'legacy' then conversation_id is null else conversation_id::text = p_fil end)
  ),
  trouves as (
    select distinct f.role, rtrim(m[1], '.,;:!*') as chemin
    from fil f,
      regexp_matches(f.texte, 'fichiers/r2/((?:generations|captures-chat|images-publiques/chat|bibliotheque)/[^][[:space:]"''<>()`?#\\]+)', 'g') m
  ),
  candidats as (
    select distinct t.chemin, b.id as fichier_id, b.nom_fichier
    from trouves t
    left join fichiers_uploades b
      on b.user_id = p_user and split_part(b.url_publique, '/fichiers/r2/', 2) = t.chemin
    where (t.chemin like 'generations/%' and t.role = 'assistant')
       or t.chemin like 'captures-chat/' || p_user::text || '/%'
       or t.chemin like 'images-publiques/chat/' || p_user::text || '/%'
       or (t.chemin like 'bibliotheque/%' and b.origine in ('chat', 'ia_generee'))
  ),
  -- Chemins repris par d'autres messages : lus en une seule passe.
  ailleurs as materialized (
    select distinct rtrim(m[1], '.,;:!*') as chemin
    from historique_conversations h,
      regexp_matches(coalesce(h.content, '') || ' ' || coalesce(h.meta::text, ''), 'fichiers/r2/((?:generations|captures-chat|images-publiques/chat|bibliotheque)/[^][[:space:]"''<>()`?#\\]+)', 'g') m
    where exists (select 1 from candidats)
      and h.id not in (select id from fil)
      and (h.content like '%fichiers/r2/%' or h.meta::text like '%fichiers/r2/%')
  )
  select c.chemin, coalesce(c.nom_fichier, regexp_replace(c.chemin, '^.*/', '')), c.fichier_id
  from candidats c
  where c.chemin not in (select chemin from ailleurs)
    and not exists (
          select 1 from partages_visuels p
          where p.retire_a is null and position(c.chemin in coalesce(p.code, '')) > 0)
    and not exists (
          select 1 from fichiers_uploades a
          where split_part(a.url_publique, '/fichiers/r2/', 2) = c.chemin
            and (a.user_id is distinct from p_user or coalesce(a.origine, '') not in ('chat', 'ia_generee')))
  order by 2
$$;
revoke all on function public.fichiers_d_un_fil(uuid, text, text) from public, anon, authenticated;
grant execute on function public.fichiers_d_un_fil(uuid, text, text) to service_role;
