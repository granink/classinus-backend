-- Connecteur Claude : ouvre les skills et les outils validés le 29/12/2026.
insert into public.outils_exposition_externe (nom_outil, expose, updated_at)
select nom, true, now()
from unnest(array[
  'gerer_skill', 'gerer_comportement_public', 'generer_site_zip', 'rechercher_video', 'lire_video',
  'lire_document_externe', 'lire_document_internet_archive', 'calculer_symbolique',
  'gerer_entree_catalogue_public', 'gerer_dossier_catalogue_public', 'basculer_etoile_catalogue_public',
  'ajouter_commentaire_catalogue_public', 'supprimer_commentaire_catalogue_public'
]) as nom
on conflict (nom_outil) do update set expose = true, updated_at = now();
