-- 05/12/2026 : sources du chat numérotées sur toute la conversation.
-- Lit, côté base, les sources déjà citées dans les messages de l'assistant d'une conversation
-- (meta.outils[*].sources), sans rapatrier les résultats complets des outils vers le backend.
-- Le filtre sur user_id empêche de lire la conversation d'une autre personne.
create or replace function public.sources_de_conversation(p_user_id uuid, p_conversation_id uuid)
returns table (numero integer, titre text, url text, reperage text)
language sql
stable
security invoker
set search_path = public
as $$
  select (s->>'numero')::integer, s->>'titre', s->>'url', s->>'reperage'
  from public.historique_conversations h,
       lateral jsonb_path_query(coalesce(h.meta->'outils', '[]'::jsonb), 'lax $[*].sources[*]') s
  where h.user_id = p_user_id
    and h.conversation_id = p_conversation_id
    and h.role = 'assistant'
    and (s->>'numero') ~ '^[0-9]+$'
  order by h.id, (s->>'numero')::integer
$$;

revoke all on function public.sources_de_conversation(uuid, uuid) from public, anon, authenticated;
grant execute on function public.sources_de_conversation(uuid, uuid) to service_role;
