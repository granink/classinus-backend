-- 07/12/2026, demande de Bourama : le drapeau "bientot" des modeles et des fournisseurs ne veut pas dire
-- "bientot", il veut dire "reserve aux abonnes". Il est renomme en reserve_abonnement.
-- Etape 1 (ce fichier, deja appliquee sur staging et production) : on AJOUTE, on ne supprime rien.
-- Etape 2 : le backend lit la nouvelle colonne (core/fournisseurs_llm.py), puis le frontend.
-- Etape 3 (fichier a part, apres les deploiements) : suppression de l'ancienne colonne et de l'ancien texte.
alter table public.fournisseurs_llm add column if not exists reserve_abonnement boolean not null default false;
update public.fournisseurs_llm set reserve_abonnement = coalesce(bientot, false);
alter table public.modeles_llm add column if not exists reserve_abonnement boolean not null default false;
update public.modeles_llm set reserve_abonnement = coalesce(bientot, false);
comment on column public.fournisseurs_llm.reserve_abonnement is 'Vrai : les modeles de ce fournisseur sont grises avec un verrou et reserves aux abonnes.';
comment on column public.modeles_llm.reserve_abonnement is 'Vrai : ce modele est grise avec un verrou et reserve aux abonnes, meme si son fournisseur est ouvert.';
-- Texte de l'info-bulle du verrou, par langue (ancienne cle : bientot).
insert into public.textes_modeles_llm (cle, langue, texte)
select 'reserve_abonnement', t.langue, t.texte from public.textes_modeles_llm t
where t.cle = 'bientot'
and not exists (select 1 from public.textes_modeles_llm x where x.cle = 'reserve_abonnement' and x.langue = t.langue);

-- Noms des niveaux d'effort de reflexion du panneau des modeles, par langue (avant : ecrits en dur dans le frontend, en francais seulement).
insert into public.textes_modeles_llm (cle, langue, texte)
select v.cle, v.langue, v.texte
from (values
  ('effort_none','fr','Aucun'),('effort_none','en','None'),
  ('effort_minimal','fr','Minimal'),('effort_minimal','en','Minimal'),
  ('effort_low','fr','Faible'),('effort_low','en','Low'),
  ('effort_medium','fr','Moyen'),('effort_medium','en','Medium'),
  ('effort_high','fr','Élevé'),('effort_high','en','High'),
  ('effort_xhigh','fr','Très élevé'),('effort_xhigh','en','Extra high'),
  ('effort_max','fr','Max'),('effort_max','en','Max'),
  ('effort_titre','fr','Effort de réflexion'),('effort_titre','en','Reasoning effort')
) as v(cle, langue, texte)
where not exists (select 1 from public.textes_modeles_llm x where x.cle = v.cle and x.langue = v.langue);
