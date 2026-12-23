/*
  Quota mensuel de la recherche approfondie (17/12/2026, demande de Boumi).

  Un compteur par personne et par mois (le mois commence le 1er, en UTC). Le serveur lit et incremente ce compteur
  avant de laisser partir un message envoye avec le bouton « Recherche approfondie » (core/recherche_approfondie.py).
  La limite n'est pas ecrite ici : le serveur la passe a la fonction, pour pouvoir la changer sans toucher a la base.

  Etape sans danger pour le serveur deja en ligne : une table et une fonction sont ajoutees, rien n'est retire.
  Relancer ce fichier est sans danger.
*/

create table if not exists public.usages_recherche_approfondie (
  user_id uuid not null references auth.users (id) on delete cascade,
  mois date not null,
  nombre integer not null default 0 check (nombre >= 0),
  updated_at timestamptz not null default now(),
  primary key (user_id, mois)
);

comment on table public.usages_recherche_approfondie is
  'FR : nombre de recherches approfondies lancees par une personne pendant un mois (premier jour du mois, UTC). EN: number of deep researches a person started during a month (first day of the month, UTC).';

/* Lecture et ecriture par le serveur seulement (cle de service) : aucune regle d'acces pour les comptes. */
alter table public.usages_recherche_approfondie enable row level security;

/*
  Ajoute une recherche au compteur du mois si la limite n'est pas atteinte, en une seule instruction (deux messages
  envoyes en meme temps ne peuvent pas depasser la limite). Renvoie le nouveau total, ou -1 si la limite est atteinte.
*/
create or replace function public.consommer_recherche_approfondie(p_user uuid, p_mois date, p_limite integer)
returns integer
language plpgsql
security definer
set search_path = public
as $$
declare
  v_nombre integer;
begin
  if p_limite is null or p_limite <= 0 then
    return -1;
  end if;
  insert into public.usages_recherche_approfondie as u (user_id, mois, nombre)
  values (p_user, p_mois, 1)
  on conflict (user_id, mois) do update
    set nombre = u.nombre + 1, updated_at = now()
    where u.nombre < p_limite
  returning u.nombre into v_nombre;
  if v_nombre is null then
    return -1;
  end if;
  return v_nombre;
end;
$$;

revoke all on function public.consommer_recherche_approfondie(uuid, date, integer) from public, anon, authenticated;
grant execute on function public.consommer_recherche_approfondie(uuid, date, integer) to service_role;
