/*
  Classinus, longs documents : modèle de la relecture finale, réglable sans redéploiement.

  Vide : la relecture utilise le modèle d'écriture du document. La ligne n'est jamais écrasée si elle existe.
*/
alter table public.parametres_outils add column if not exists valeur_texte text;

insert into public.parametres_outils (cle, valeur, valeur_texte)
values ('document_long_modele_relecture', 0, '')
on conflict (cle) do nothing;
