/*
  Noms des abonnements affichés dans le bouton profil (15/12/2026, demande de Bourama).
  Chaque palier a son nom en français et en anglais, dans la même table que les autres textes des
  modèles (textes_modeles_llm). Clé : palier_nom_<palier>. Le palier le plus bas, celui de quelqu'un
  qui n'a rien débloqué, s'appelle Free. Relancer ce fichier est sans danger (mise à jour sur conflit).
*/
insert into public.textes_modeles_llm (cle, langue, texte) values
  ('palier_nom_essentiel', 'fr', 'Free'),
  ('palier_nom_essentiel', 'en', 'Free'),
  ('palier_nom_pro', 'fr', 'Pro'),
  ('palier_nom_pro', 'en', 'Pro'),
  ('palier_nom_premium', 'fr', 'Premium'),
  ('palier_nom_premium', 'en', 'Premium'),
  ('palier_nom_max', 'fr', 'Max'),
  ('palier_nom_max', 'en', 'Max'),
  ('palier_nom_ultra', 'fr', 'Ultra'),
  ('palier_nom_ultra', 'en', 'Ultra')
on conflict (cle, langue) do update set texte = excluded.texte, updated_at = now();
