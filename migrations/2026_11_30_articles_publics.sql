/* Articles publics (30/11/2026, demande de Bourama).
   Un article est écrit en markdown, avec une image de couverture et des images dans le texte. Il est publié soit à titre
   individuel (produit_id vide, adresse /communaute/articles/<slug>), soit au nom d'un produit public (adresse
   /produits/<slug du produit>/articles/<slug>). Publication immédiate, retrait sur signalement ou par un administrateur.
   auteur_id : la personne qui a écrit l'article, même quand il est publié au nom d'un produit. Supprimé avec le compte.
   produit_id : supprimé avec le produit (les articles publiés au nom du produit partent avec lui).
   couverture_chemin : image de couverture, fichier dans R2 (images-publiques/articles/<compte>/).
   Rejouable sans effet de bord. */

create table if not exists public.articles_publics (
    id uuid primary key default gen_random_uuid(),
    auteur_id uuid not null references auth.users(id) on delete cascade,
    produit_id uuid references public.produits_publics(id) on delete cascade,
    titre text not null check (char_length(titre) between 3 and 120),
    slug text not null,
    contenu text not null default '' check (char_length(contenu) <= 50000),
    couverture_chemin text,
    statut text not null default 'publie' check (statut in ('publie', 'retire')),
    retire_motif text,
    retire_le timestamptz,
    publie_le timestamptz not null default now(),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- Une adresse par article : unique parmi les articles individuels, et unique à l'intérieur d'un produit.
create unique index if not exists articles_publics_slug_individuel_idx
    on public.articles_publics (slug) where produit_id is null;
create unique index if not exists articles_publics_slug_produit_idx
    on public.articles_publics (produit_id, slug) where produit_id is not null;
create index if not exists articles_publics_liste_idx on public.articles_publics (statut, publie_le desc);
create index if not exists articles_publics_auteur_idx on public.articles_publics (auteur_id);
create index if not exists articles_publics_produit_idx on public.articles_publics (produit_id) where produit_id is not null;

alter table public.articles_publics enable row level security;
comment on table public.articles_publics is
    'Articles publics (individuels ou au nom d''un produit). Lecture et écriture uniquement par le backend (rôle de service).';

/* Rédacteurs d'un produit : des personnes que le créateur autorise, par adresse e-mail (en minuscules), à publier des
   articles au nom de son produit. L'autorisation est vérifiée avec l'adresse e-mail du compte connecté : elle marche
   même si la personne s'inscrit après avoir été ajoutée. */
create table if not exists public.produits_redacteurs (
    produit_id uuid not null references public.produits_publics(id) on delete cascade,
    email text not null check (email = lower(email) and char_length(email) between 5 and 254),
    ajoute_par uuid references auth.users(id) on delete set null,
    created_at timestamptz not null default now(),
    primary key (produit_id, email)
);
create index if not exists produits_redacteurs_email_idx on public.produits_redacteurs (email);
alter table public.produits_redacteurs enable row level security;
comment on table public.produits_redacteurs is
    'Personnes autorisées (par e-mail) à publier des articles au nom d''un produit public. Backend seulement.';

/* Signalement d'un article. Le signalement part avec l'article supprimé, comme pour les produits. */
alter table public.signalements_bibliotheque
    add column if not exists article_public_id uuid references public.articles_publics(id) on delete cascade;
create index if not exists signalements_bibliotheque_article_public_id_idx
    on public.signalements_bibliotheque (article_public_id) where article_public_id is not null;
