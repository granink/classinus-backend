/*
  Suite de 2026_12_17_free_fable_ultra_recherche_approfondie.sql (17/12/2026, remarque de Bourama) : les textes
  suivent le style qui existe deja. Pas de phrase « Reserve a Ultra » : dans le tableau, Fable 5.2 est une ligne avec
  ses colonnes (non, non, non, Sur ton crédit), dans les cartes c'est « a partir de Ultra » comme « a partir de Max »,
  et dans le panneau des modeles le badge de Fable est Ultra (comme le badge Max des autres modeles Elite).
*/
insert into public.textes_modeles_llm (cle, langue, texte) values
  ('badge_abonnement_ultra', 'fr', 'Ultra'),
  ('badge_abonnement_ultra', 'en', 'Ultra')
on conflict (cle, langue) do update set texte = excluded.texte, updated_at = now();

update public.textes_modeles_llm set updated_at = now(), texte = case cle || '/' || langue
  when 'attente_comp_modeles_lignes/fr' then replace(texte, 'Réservé à Ultra ({modeles:reserve_ultra})#', '{modeles:reserve_ultra}#')
  when 'attente_comp_modeles_lignes/en' then replace(texte, 'Reserved to Ultra ({modeles:reserve_ultra})#', '{modeles:reserve_ultra}#')
  when 'attente_palier_10_points/fr' then replace(texte, '~Réservé à Ultra : {modeles:reserve_ultra}', '~{modeles:reserve_ultra} : à partir de Ultra')
  when 'attente_palier_10_points/en' then replace(texte, '~Reserved to Ultra: {modeles:reserve_ultra}', '~{modeles:reserve_ultra}: from Ultra')
  when 'attente_palier_17_points/fr' then replace(texte, '~Réservé à Ultra : {modeles:reserve_ultra}', '~{modeles:reserve_ultra} : à partir de Ultra')
  when 'attente_palier_17_points/en' then replace(texte, '~Reserved to Ultra: {modeles:reserve_ultra}', '~{modeles:reserve_ultra}: from Ultra')
  when 'attente_palier_17_inclus/fr' then replace(texte, 'Les modèles Élite, sauf ceux réservés à Ultra', 'Les modèles Élite, sauf {modeles:reserve_ultra}')
  when 'attente_palier_17_inclus/en' then replace(texte, 'Elite models, except those reserved to Ultra', 'Elite models, except {modeles:reserve_ultra}')
  when 'attente_palier_20_inclus/fr' then replace(texte, 'Modèles réservés à Ultra : {modeles:reserve_ultra}', 'Accès à {modeles:reserve_ultra}')
  when 'attente_palier_20_inclus/en' then replace(texte, 'Models reserved to Ultra: {modeles:reserve_ultra}', 'Access to {modeles:reserve_ultra}')
  else texte end
where cle || '/' || langue in (
  'attente_comp_modeles_lignes/fr','attente_comp_modeles_lignes/en','attente_palier_10_points/fr','attente_palier_10_points/en',
  'attente_palier_17_points/fr','attente_palier_17_points/en','attente_palier_17_inclus/fr','attente_palier_17_inclus/en',
  'attente_palier_20_inclus/fr','attente_palier_20_inclus/en');
