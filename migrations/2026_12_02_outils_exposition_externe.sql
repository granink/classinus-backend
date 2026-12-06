/*
  Classinus : interrupteur d'exposition externe des outils (02/12/2026, demande de Bourama).

  Un outil s'ecrit UNE seule fois, pour Classinus. Pour qu'un client externe (par exemple Claude, par le
  serveur MCP /mcp/espace) puisse l'utiliser, il suffit de passer son interrupteur a "expose". Rien n'est
  reecrit. Voir docs/chantiers/OUTILS_EXTERNES_INTERRUPTEUR.fr.md.

  - Une ligne par outil. Pas de ligne = outil ferme en externe : un nouvel outil est donc ferme par defaut.
  - Table separee de registre_outils_plateforme a dessein : l'insertion dans cette derniere declenche une
    notification "nouvel outil disponible" aux utilisateurs (incident du 10/09/2026). Ici aucune notification.
  - Le nom n'est PAS limite par une contrainte vers une liste : le code verifie que l'outil existe et qu'il
    peut etre expose, pour que l'ajout d'un outil ne demande aucune migration.
  - modifie_par est la personne administratrice qui a bascule l'interrupteur : ce n'est pas une donnee d'un
    utilisateur ordinaire. ON DELETE SET NULL, donc la suppression d'un compte n'est jamais bloquee.
  - RLS activee sans aucune regle : seul le backend (cle secrete Supabase) lit et ecrit.

  A appliquer APRES le deploiement du code. Tant que la table n'existe pas, le code garde tout ferme.
  Pour tout fermer d'un coup : update public.outils_exposition_externe set expose = false;
*/

create table if not exists public.outils_exposition_externe (
  nom_outil text primary key check (nom_outil ~ '^[a-z0-9_]{1,100}$'),
  expose boolean not null default false,
  modifie_par uuid references auth.users(id) on delete set null,
  updated_at timestamptz not null default now()
);

create index if not exists outils_exposition_externe_actifs_idx
  on public.outils_exposition_externe (nom_outil)
  where expose;

alter table public.outils_exposition_externe enable row level security;

comment on table public.outils_exposition_externe is
  'FR : interrupteur par outil pour l''exposer au serveur MCP externe (/mcp/espace). Pas de ligne = ferme. EN: per-tool switch to expose it on the external MCP server (/mcp/espace). No row = closed.';
