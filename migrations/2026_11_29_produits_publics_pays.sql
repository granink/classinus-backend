/* Produits publics, pays (29/11/2026, demande de Bourama : filtre par pays sur la liste des produits).
   pays : pays du produit choisis par son créateur (facultatif, plusieurs possibles). Les valeurs viennent de la
   même liste que la bibliothèque publique (table bibliotheque_publique_pays) et s'y ajoutent si elles sont nouvelles. */

alter table public.produits_publics
    add column if not exists pays text[] not null default '{}';

create index if not exists produits_publics_pays_idx on public.produits_publics using gin (pays);
