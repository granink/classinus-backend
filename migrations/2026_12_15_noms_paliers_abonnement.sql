/*
  Noms des abonnements affichés dans le bouton profil (15/12/2026, demande de Bourama).
  Ce sont les noms de la page abonnements : Pro, Max et Ultra (mêmes mots que attente_palier_nom_10, _17
  et _20), plus Free pour quelqu'un qui n'a rien débloqué (le palier le plus bas). Clé :
  palier_nom_<palier>, en français et en anglais, dans textes_modeles_llm. Il n'y a volontairement pas de
  nom pour le palier technique premium, qui n'est pas un abonnement de la page : sans nom, le bouton
  n'affiche pas d'étiquette. Relancer ce fichier est sans danger (mise à jour sur conflit).
*/
insert into public.textes_modeles_llm (cle, langue, texte) values
  ('palier_nom_essentiel', 'fr', 'Free'),
  ('palier_nom_essentiel', 'en', 'Free'),
  ('palier_nom_pro', 'fr', 'Pro'),
  ('palier_nom_pro', 'en', 'Pro'),
  ('palier_nom_max', 'fr', 'Max'),
  ('palier_nom_max', 'en', 'Max'),
  ('palier_nom_ultra', 'fr', 'Ultra'),
  ('palier_nom_ultra', 'en', 'Ultra')
on conflict (cle, langue) do update set texte = excluded.texte, updated_at = now();
