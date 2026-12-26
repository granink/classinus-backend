/*
  Une recherche approfondie n'est comptee que si elle aboutit (25/12/2026).

  Le serveur reserve une recherche avant le tour (consommer_recherche_approfondie) et la rend avec cette
  fonction quand elle n'a pas ete lancee ou a echoue (core/suivi_recherche_approfondie.py).

  Etape sans danger : une fonction est ajoutee, rien n'est retire. Relancer ce fichier est sans danger.
*/

create or replace function public.rembourser_recherche_approfondie(p_user uuid, p_mois date)
returns void
language sql
security definer
set search_path = public
as $$
  update public.usages_recherche_approfondie
     set nombre = nombre - 1, updated_at = now()
   where user_id = p_user and mois = p_mois and nombre > 0;
$$;

revoke all on function public.rembourser_recherche_approfondie(uuid, date) from public, anon, authenticated;
grant execute on function public.rembourser_recherche_approfondie(uuid, date) to service_role;
