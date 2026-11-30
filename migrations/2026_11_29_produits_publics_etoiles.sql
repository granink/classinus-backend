/* Produits publics, étoiles (29/11/2026, demande de Bourama).
   Même principe que le reste du catalogue public : une étoile par personne et par élément, seul le total
   compte. Le total est gardé sur la ligne du produit (etoiles_count) pour ne jamais recompter à l'affichage.
   Les étoiles elles-mêmes restent dans etoiles_catalogue_public, dont la liste des types accepte « produit ». */

alter table public.produits_publics
    add column if not exists etoiles_count integer not null default 0;

alter table public.etoiles_catalogue_public
    drop constraint etoiles_catalogue_public_type_element_check,
    add constraint etoiles_catalogue_public_type_element_check
        check (type_element = any (array['fichier'::text, 'dossier'::text, 'skill'::text, 'clovis'::text, 'programme'::text, 'produit'::text]));
