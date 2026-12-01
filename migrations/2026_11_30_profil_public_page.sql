/* Page profil publique (30/11/2026, demande de Bourama).
   Chaque personne peut avoir une page publique classinus.com/son-nom, indexée par Google, seulement si elle
   rend son profil public (profiles.profil_public, déjà existant). Rien n'est obligatoire.
   github_login : renseigné uniquement après une vraie connexion GitHub (c'est la preuve que le compte est le sien).
   lien_linkedin, whatsapp, email_contact : facultatifs, affichés sur la page publique seulement si remplis.
   profils_slugs_anciens : quand le nom change, l'adresse change avec, et l'ancienne adresse renvoie vers la nouvelle.
   Un ancien nom d'adresse reste réservé à son ancienne personne, personne d'autre ne peut le prendre. */

alter table public.profiles
    add column if not exists github_login text,
    add column if not exists lien_linkedin text,
    add column if not exists whatsapp text,
    add column if not exists email_contact text;

create table if not exists public.profils_slugs_anciens (
    slug text primary key,
    user_id uuid not null references auth.users(id) on delete cascade,
    created_at timestamptz not null default now()
);

create index if not exists profils_slugs_anciens_user_idx on public.profils_slugs_anciens (user_id);

alter table public.profils_slugs_anciens enable row level security;

comment on table public.profils_slugs_anciens is
    'Anciennes adresses de pages profil. Lecture et écriture uniquement par le backend (rôle de service).';
