/*
  Limites de la recherche approfondie en base (17/12/2026, demande de Boumi : rien en dur dans le code).

  - abonnements.recherches_approfondies_par_mois : limite par mois de chaque abonnement, vide = illimite.
  - profiles.recherche_approfondie_illimitee : vrai = illimite pour cette personne, quel que soit son abonnement.
  Relancer ce fichier est sans danger. Les valeurs (free = 2, une personne illimitee) se changent ici, sans toucher au code.
*/
alter table public.abonnements add column if not exists recherches_approfondies_par_mois smallint check (recherches_approfondies_par_mois >= 0);
comment on column public.abonnements.recherches_approfondies_par_mois is 'FR : nombre de recherches approfondies par mois pour cet abonnement, vide = illimite. EN: deep researches per month for this plan, empty = unlimited.';
update public.abonnements set recherches_approfondies_par_mois = 2 where cle = 'free';

alter table public.profiles add column if not exists recherche_approfondie_illimitee boolean not null default false;
comment on column public.profiles.recherche_approfondie_illimitee is 'FR : vrai = recherches approfondies illimitees pour cette personne, quel que soit son abonnement. EN: true = unlimited deep researches for this person, whatever the plan.';
update public.profiles set recherche_approfondie_illimitee = true where user_id = (select id from auth.users where lower(email) = 'petitboura26@gmail.com');
