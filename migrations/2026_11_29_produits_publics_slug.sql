/* Produits publics, nom dans l'adresse (29/11/2026, demande de Bourama : le lien d'un produit porte son nom, pas des chiffres).
   slug : nom d'adresse unique, fixé à la publication (ex. mon-produit, mon-produit-2). Les produits déjà publiés
   reçoivent le leur ici ; leurs anciens liens par identifiant continuent de marcher (le site les redirige vers le nouveau). */

alter table public.produits_publics
    add column if not exists slug text;

with base as (
    select id, publie_le,
           coalesce(nullif(left(trim(both '-' from regexp_replace(
               lower(translate(nom, 'àáâãäåçèéêëìíîïñòóôõöùúûüýÿÀÁÂÃÄÅÇÈÉÊËÌÍÎÏÑÒÓÔÕÖÙÚÛÜÝ', 'aaaaaaceeeeiiiinooooouuuuyyaaaaaaceeeeiiiinooooouuuuy')),
               '[^a-z0-9]+', '-', 'g')), 60), ''), 'produit') as brut
    from public.produits_publics
    where slug is null
),
numerote as (
    select id, brut,
           row_number() over (partition by brut order by publie_le, id) as rang
    from base
)
update public.produits_publics p
set slug = case
        when n.brut in ('mes-produits', 'placeholder', 'filtres', 'images', 'capture', 'apercu-site') then n.brut || '-' || (n.rang + 1)
        when n.rang = 1 then n.brut
        else n.brut || '-' || n.rang
    end
from numerote n
where p.id = n.id;

create unique index if not exists produits_publics_slug_uniq on public.produits_publics (slug) where slug is not null;
