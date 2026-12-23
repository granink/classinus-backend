/*
  Retrait des anciennes etiquettes de classement des modeles (16/12/2026, demande de Bourama).
  ETAPE 3 SUR 3, A LANCER QUAND LES ETAPES 1 ET 2 SONT FAITES ET VERIFIEES (nouveau serveur en ligne, page
  Abonnements correcte). Le nouveau serveur ne lit plus ces colonnes ; l'ancien serveur ne marcherait plus.

  Retire modeles_llm.palier (essentiel, pro, premium, max, ultra) et modeles_llm.niveau (1 a 5) : le groupe
  (1 a 5) est la seule classification d'un modele. Un nouveau modele s'ajoute avec son groupe, sans palier.
*/

alter table public.modeles_llm alter column groupe set not null;

do $$
begin
  if not exists (
    select 1 from pg_constraint
    where conrelid = 'public.modeles_llm'::regclass and conname = 'modeles_llm_groupe_entre_1_et_5'
  ) then
    alter table public.modeles_llm
      add constraint modeles_llm_groupe_entre_1_et_5 check (groupe between 1 and 5);
  end if;
end $$;

alter table public.modeles_llm drop constraint if exists modeles_llm_distributeur_palier_key;
alter table public.modeles_llm drop column if exists palier;
alter table public.modeles_llm drop column if exists niveau;

comment on table public.modeles_llm is
  'FR : un modele par ligne : fournisseur, groupe (1 Elite, 2 Puissant, 3 Avance, 4 Standard, 5 Basique), identifiant chez le fournisseur et nom affiche. Un seul modele par fournisseur et par groupe. EN: one model per row: provider, group (1 Elite, 2 Powerful, 3 Advanced, 4 Standard, 5 Basic), provider model id and display name. One model per provider and group.';
