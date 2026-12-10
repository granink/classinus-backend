/* Produits gardés sans être publiés et liens personnalisables (10/12/2026, demande de Bourama).
   Chaque lien Classinus (site, widget, animation, dessin) devient un produit au statut brouillon.
   partages_visuels.slug : nom choisi pour l'adresse /partage/<slug>. L'ancien lien par identifiant marche toujours. */

alter table public.partages_visuels add column if not exists slug text;
create unique index if not exists partages_visuels_slug_uniq on public.partages_visuels (slug) where slug is not null;

alter table public.produits_publics
    add column if not exists partage_id text references public.partages_visuels(id) on delete set null;
create unique index if not exists produits_publics_partage_uniq on public.produits_publics (partage_id) where partage_id is not null;

alter table public.produits_publics drop constraint if exists produits_publics_statut_check;
alter table public.produits_publics add constraint produits_publics_statut_check
    check (statut in ('publie', 'retire', 'brouillon'));
alter table public.produits_publics drop constraint if exists produits_publics_accroche_check;
alter table public.produits_publics add constraint produits_publics_accroche_check
    check (char_length(accroche) <= 140 and (statut = 'brouillon' or char_length(accroche) >= 5));

/* Liens déjà actifs : ils apparaissent aussi dans Mes produits. Leur adresse ne change pas. */
insert into public.produits_publics (auteur_id, nom, accroche, type_produit, url, statut, partage_id)
select user_id,
       case when char_length(coalesce(titre, '')) >= 2 then left(titre, 80) else 'Sans titre' end,
       '', 'site', 'https://classinus.com/partage/' || id, 'brouillon', id
from public.partages_visuels
where retire_a is null
on conflict do nothing;
