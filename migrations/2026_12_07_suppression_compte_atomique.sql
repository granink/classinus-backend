-- Suppression de compte atomique (7 décembre 2026, audit de confidentialité, point 16).
-- Account deletion in one transaction (7 December 2026, privacy audit, point 16).
--
-- FR : toutes les lignes d'un compte partent dans UNE transaction : si une étape échoue, rien n'est supprimé et
-- la personne peut réessayer. La liste des étapes vient de core/purge_compte.py (une seule source de vérité, pas de
-- copie ici). Le compte Auth est supprimé dans la même transaction.
-- EN: every row of an account goes in ONE transaction: if one step fails nothing is deleted and the person can retry.
-- The list of steps comes from core/purge_compte.py (single source of truth, no copy here). The Auth account is
-- deleted in the same transaction.
--
-- Étapes acceptées (op) / accepted steps:
--   supprimer            : delete from table where col = compte
--   supprimer_et_lire    : idem, et renvoie les valeurs distinctes de la colonne "lire" (chemins de stockage)
--   annuler              : update table set col = null where col = compte
--   supprimer_par_parent : delete from table where col in (select parent_cle from parent_table where parent_col = compte)
--   lire_par_parent      : renvoie les valeurs distinctes de "lire" des lignes liées au compte par un parent
--   supprimer_par_email  : delete from table where lower(col) = lower(email du compte)
-- Une table absente de la base est ignorée et signalée dans "ignorees" (une base de test peut ne pas avoir toutes
-- les tables). Une colonne absente fait échouer la transaction.

create or replace function public.purger_compte_atomique(
  p_user_id uuid,
  p_email text,
  p_etapes jsonb,
  p_supprimer_auth boolean default true
) returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  e jsonb;
  op text;
  t text;
  c text;
  l text;
  pt text;
  pc text;
  pk text;
  type_c text;
  nb bigint;
  total bigint := 0;
  lues jsonb := '{}'::jsonb;
  valeurs jsonb;
  ignorees jsonb := '[]'::jsonb;
begin
  if p_user_id is null then
    raise exception 'compte manquant';
  end if;

  for e in select * from jsonb_array_elements(coalesce(p_etapes, '[]'::jsonb)) loop
    op := e->>'op';
    t := e->>'table';
    c := e->>'col';
    l := e->>'lire';
    pt := e->>'parent_table';
    pc := e->>'parent_col';
    pk := e->>'parent_cle';

    if to_regclass(format('public.%I', t)) is null then
      ignorees := ignorees || to_jsonb(t);
      continue;
    end if;

    select format_type(a.atttypid, a.atttypmod) into type_c
      from pg_attribute a
     where a.attrelid = format('public.%I', t)::regclass and a.attname = c and not a.attisdropped;
    if type_c is null then
      raise exception 'colonne inconnue : %.%', t, c;
    end if;

    if op = 'supprimer' then
      execute format('delete from public.%I where %I = $1::%s', t, c, type_c) using p_user_id::text;
      get diagnostics nb = row_count;
      total := total + nb;
    elsif op = 'supprimer_et_lire' then
      execute format(
        'with d as (delete from public.%I where %I = $1::%s returning %I as v) '
        'select coalesce(jsonb_agg(distinct v), ''[]''::jsonb) from d', t, c, type_c, l
      ) into valeurs using p_user_id::text;
      lues := jsonb_set(lues, array[t || '.' || l], coalesce(lues->(t || '.' || l), '[]'::jsonb) || valeurs, true);
    elsif op = 'annuler' then
      execute format('update public.%I set %I = null where %I = $1::%s', t, c, c, type_c) using p_user_id::text;
    elsif op = 'supprimer_par_parent' then
      execute format(
        'delete from public.%I where %I in (select %I from public.%I where %I = $1::uuid)', t, c, pk, pt, pc
      ) using p_user_id;
      get diagnostics nb = row_count;
      total := total + nb;
    elsif op = 'lire_par_parent' then
      execute format(
        'select coalesce(jsonb_agg(distinct v), ''[]''::jsonb) from (select %I as v from public.%I where %I in '
        '(select %I from public.%I where %I = $1::uuid)) s', l, t, c, pk, pt, pc
      ) into valeurs using p_user_id;
      lues := jsonb_set(lues, array[t || '.' || l], coalesce(lues->(t || '.' || l), '[]'::jsonb) || valeurs, true);
    elsif op = 'supprimer_par_email' then
      if coalesce(p_email, '') <> '' then
        execute format('delete from public.%I where lower(%I) = lower($1)', t, c) using p_email;
        get diagnostics nb = row_count;
        total := total + nb;
      end if;
    else
      raise exception 'etape inconnue : %', op;
    end if;
  end loop;

  -- Plaintes de droit d'auteur / copyright complaints: the record is kept (target, reason, date, sworn statement),
  -- because it documents how the platform handled a complaint. The personal details of the person who filed it are
  -- replaced when that person is the account being deleted (same e-mail address). The columns are NOT NULL.
  if coalesce(p_email, '') <> '' and to_regclass('public.signalements_bibliotheque') is not null then
    update public.signalements_bibliotheque
       set plaignant_email = 'compte-supprime@exemple.invalid',
           plaignant_nom = 'Compte supprimé',
           plaignant_organisation = null
     where lower(plaignant_email) = lower(p_email);
  end if;

  if p_supprimer_auth then
    delete from auth.users where id = p_user_id;
  end if;

  return jsonb_build_object('lignes_supprimees', total, 'lues', lues, 'ignorees', ignorees);
end;
$$;

revoke all on function public.purger_compte_atomique(uuid, text, jsonb, boolean) from public, anon, authenticated;
grant execute on function public.purger_compte_atomique(uuid, text, jsonb, boolean) to service_role;

comment on function public.purger_compte_atomique(uuid, text, jsonb, boolean) is
  'Supprime toutes les données d''un compte dans une seule transaction (appelée par core/purge_compte.py). Réservée au service_role.';

-- Texte légal en anglais / legal text in English (rule: every visible text exists in both languages).
alter table public.contenu_legal add column if not exists titre_en text;
alter table public.contenu_legal add column if not exists contenu_markdown_en text;
