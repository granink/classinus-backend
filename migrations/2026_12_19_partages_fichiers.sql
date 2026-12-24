/*
  Classinus : partage par lien d'un fichier généré (document, image, tableur...) (19/12/2026, demande de Bourama).

  partages_visuels.type accepte maintenant 'fichier'. Pour ce type, la colonne code contient un petit JSON
  {url, nom, extension} : le fichier reste dans le stockage de Classinus, seule son adresse est gardée.
*/

alter table public.partages_visuels drop constraint if exists partages_visuels_type_check;
alter table public.partages_visuels
  add constraint partages_visuels_type_check check (type in ('widget', 'animation', 'svg', 'fichier'));
