/* Produits publics, vie de la communauté (29 et 30/11/2026, demande de Bourama).
   Étoile (une par personne), commentaires avec j'aime et je n'aime pas, partage, tris de la liste et
   signalement d'un commentaire. Les produits réutilisent les tables communes du catalogue public avec
   type_element = 'produit'.

   Les compteurs sont tenus à jour À L'ÉCRITURE, directement en base (déclencheurs) : deux clics au même
   instant ne s'écrasent pas, et la suppression d'un compte (cascade) les corrige toute seule.
   Rejouable sans effet de bord. */

alter table public.produits_publics
    add column if not exists etoiles_count integer not null default 0,
    add column if not exists commentaires_count integer not null default 0,
    add column if not exists partages_count integer not null default 0;

alter table public.etoiles_catalogue_public drop constraint if exists etoiles_catalogue_public_type_element_check;
alter table public.etoiles_catalogue_public add constraint etoiles_catalogue_public_type_element_check
    check (type_element in ('fichier', 'dossier', 'skill', 'clovis', 'programme', 'produit'));

alter table public.commentaires_catalogue_public drop constraint if exists commentaires_catalogue_public_type_element_check;
alter table public.commentaires_catalogue_public add constraint commentaires_catalogue_public_type_element_check
    check (type_element in ('fichier', 'dossier', 'skill', 'clovis', 'programme', 'produit'));

alter table public.commentaires_catalogue_public
    add column if not exists likes_count integer not null default 0,
    add column if not exists dislikes_count integer not null default 0;

-- Une réaction par personne et par commentaire : 1 = j'aime, -1 = je n'aime pas.
create table if not exists public.reactions_commentaires_catalogue_public (
    commentaire_id uuid not null references public.commentaires_catalogue_public(id) on delete cascade,
    utilisateur_id uuid not null references auth.users(id) on delete cascade,
    valeur smallint not null check (valeur in (-1, 1)),
    created_at timestamptz not null default now(),
    primary key (commentaire_id, utilisateur_id)
);
create index if not exists reactions_commentaires_catalogue_public_utilisateur_idx
    on public.reactions_commentaires_catalogue_public (utilisateur_id);
-- Aucune règle d'accès : seul le backend (rôle de service) lit et écrit.
alter table public.reactions_commentaires_catalogue_public enable row level security;

-- Signalement d'un commentaire. Le signalement reste (avec son motif) quand le commentaire est supprimé.
alter table public.signalements_bibliotheque
    add column if not exists commentaire_id uuid references public.commentaires_catalogue_public(id) on delete set null;
create index if not exists signalements_bibliotheque_commentaire_id_idx
    on public.signalements_bibliotheque (commentaire_id) where commentaire_id is not null;

-- Compteurs d'étoiles et de commentaires d'un produit.
create or replace function public.compter_etoiles_produit_public()
returns trigger language plpgsql security definer set search_path = public as $$
begin
    if tg_op = 'INSERT' and new.type_element = 'produit' then
        update public.produits_publics set etoiles_count = etoiles_count + 1 where id = new.element_id;
    elsif tg_op = 'DELETE' and old.type_element = 'produit' then
        update public.produits_publics set etoiles_count = greatest(etoiles_count - 1, 0) where id = old.element_id;
    end if;
    return null;
end;
$$;

create or replace function public.compter_commentaires_produit_public()
returns trigger language plpgsql security definer set search_path = public as $$
begin
    if tg_op = 'INSERT' and new.type_element = 'produit' then
        update public.produits_publics set commentaires_count = commentaires_count + 1 where id = new.element_id;
    elsif tg_op = 'DELETE' and old.type_element = 'produit' then
        update public.produits_publics set commentaires_count = greatest(commentaires_count - 1, 0) where id = old.element_id;
    end if;
    return null;
end;
$$;

create or replace function public.compter_reactions_commentaire()
returns trigger language plpgsql security definer set search_path = public as $$
begin
    if tg_op in ('UPDATE', 'DELETE') then
        update public.commentaires_catalogue_public
        set likes_count = greatest(likes_count - (old.valeur = 1)::int, 0),
            dislikes_count = greatest(dislikes_count - (old.valeur = -1)::int, 0)
        where id = old.commentaire_id;
    end if;
    if tg_op in ('INSERT', 'UPDATE') then
        update public.commentaires_catalogue_public
        set likes_count = likes_count + (new.valeur = 1)::int,
            dislikes_count = dislikes_count + (new.valeur = -1)::int
        where id = new.commentaire_id;
    end if;
    return null;
end;
$$;

-- Un produit supprimé emporte ses étoiles et ses commentaires (aucune clé étrangère possible : table commune).
create or replace function public.effacer_communaute_produit_public()
returns trigger language plpgsql security definer set search_path = public as $$
begin
    delete from public.etoiles_catalogue_public where type_element = 'produit' and element_id = old.id;
    delete from public.commentaires_catalogue_public where type_element = 'produit' and element_id = old.id;
    return null;
end;
$$;

drop trigger if exists compter_etoiles_produit_public on public.etoiles_catalogue_public;
create trigger compter_etoiles_produit_public after insert or delete on public.etoiles_catalogue_public
    for each row execute function public.compter_etoiles_produit_public();

drop trigger if exists compter_commentaires_produit_public on public.commentaires_catalogue_public;
create trigger compter_commentaires_produit_public after insert or delete on public.commentaires_catalogue_public
    for each row execute function public.compter_commentaires_produit_public();

drop trigger if exists compter_reactions_commentaire on public.reactions_commentaires_catalogue_public;
create trigger compter_reactions_commentaire after insert or update or delete on public.reactions_commentaires_catalogue_public
    for each row execute function public.compter_reactions_commentaire();

drop trigger if exists effacer_communaute_produit_public on public.produits_publics;
create trigger effacer_communaute_produit_public after delete on public.produits_publics
    for each row execute function public.effacer_communaute_produit_public();

-- Partage compté à chaque clic, en une seule instruction. Produit publié uniquement.
create or replace function public.incrementer_partage_produit_public(p_produit_id uuid)
returns integer language sql security definer set search_path = public as $$
    update public.produits_publics set partages_count = partages_count + 1
    where id = p_produit_id and statut = 'publie'
    returning partages_count;
$$;

revoke all on function public.compter_etoiles_produit_public() from public, anon, authenticated;
revoke all on function public.compter_commentaires_produit_public() from public, anon, authenticated;
revoke all on function public.compter_reactions_commentaire() from public, anon, authenticated;
revoke all on function public.effacer_communaute_produit_public() from public, anon, authenticated;
revoke all on function public.incrementer_partage_produit_public(uuid) from public, anon, authenticated;
grant execute on function public.incrementer_partage_produit_public(uuid) to service_role;

-- Tris de la liste : plus likés, plus visités, plus commentés (le plus récent départage les égalités).
create index if not exists produits_publics_tri_etoiles_idx
    on public.produits_publics (etoiles_count desc, publie_le desc) where statut = 'publie';
create index if not exists produits_publics_tri_visites_idx
    on public.produits_publics (visites_site_count desc, publie_le desc) where statut = 'publie';
create index if not exists produits_publics_tri_commentaires_idx
    on public.produits_publics (commentaires_count desc, publie_le desc) where statut = 'publie';
