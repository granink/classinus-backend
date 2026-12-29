/*
  Classinus, longs documents : modèle économique des résumés, réglable sans redéploiement.

  parametres_outils.valeur est un entier : la colonne valeur_texte porte les réglages en texte.
  La ligne n'est jamais écrasée si elle existe déjà.
*/
alter table public.parametres_outils add column if not exists valeur_texte text;

insert into public.parametres_outils (cle, valeur, valeur_texte)
values ('document_long_modele_resume', 0, 'deepseek-v4-flash')
on conflict (cle) do nothing;
