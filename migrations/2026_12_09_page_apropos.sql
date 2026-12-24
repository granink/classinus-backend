-- 09/12/2026, demande de Bourama : la page publique À propos (/a-propos), créée vide. Elle rejoint Découvrir,
-- Documentation, News et Blog dans pages_site. Seuls son nom dans la barre de navigation et le titre de son
-- référencement sont posés, en français et en anglais ; le reste (haut de page, blocs) s'ajoute depuis /admin/pages.

alter table public.pages_site drop constraint if exists pages_site_page_check;
alter table public.pages_site
  add constraint pages_site_page_check check (page in ('decouvrir', 'documentation', 'news', 'blog', 'apropos'));

insert into public.pages_site (page, type, cle, titre_fr, titre_en) values
  ('apropos', 'libelle', 'nom', 'À propos', 'About'),
  ('apropos', 'libelle', 'seo', 'À propos | Classinus', 'About | Classinus')
on conflict (page, cle) do nothing;
