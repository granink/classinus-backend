/* Produits publics, compteurs de clics (29/11/2026, demande de Bourama).
   ouvertures_count   : nombre de fois où la page du produit a été ouverte par un visiteur.
   visites_site_count : nombre de clics sur « Visiter », vers le site du créateur.
   Chaque clic compte, sans dédoublonnage par personne (même règle que le catalogue public).
   La fonction ajoute 1 directement en base : deux clics au même instant ne s'écrasent pas.
   Seul le backend (rôle de service) peut l'appeler. */

alter table public.produits_publics
    add column if not exists ouvertures_count integer not null default 0,
    add column if not exists visites_site_count integer not null default 0;

create or replace function public.incrementer_clic_produit_public(p_produit_id uuid, p_colonne text)
returns table (ouvertures_count integer, visites_site_count integer)
language plpgsql
security definer
set search_path = public
as $$
begin
    if p_colonne = 'ouvertures_count' then
        return query
            update public.produits_publics p
            set ouvertures_count = p.ouvertures_count + 1
            where p.id = p_produit_id and p.statut = 'publie'
            returning p.ouvertures_count, p.visites_site_count;
    elsif p_colonne = 'visites_site_count' then
        return query
            update public.produits_publics p
            set visites_site_count = p.visites_site_count + 1
            where p.id = p_produit_id and p.statut = 'publie'
            returning p.ouvertures_count, p.visites_site_count;
    else
        raise exception 'colonne de clic inconnue : %', p_colonne;
    end if;
end;
$$;

revoke all on function public.incrementer_clic_produit_public(uuid, text) from public, anon, authenticated;
grant execute on function public.incrementer_clic_produit_public(uuid, text) to service_role;
