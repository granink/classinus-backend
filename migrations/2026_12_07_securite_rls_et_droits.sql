/*
  Classinus : sécurité de la base (07/12/2026, correctif de l'audit du dépôt).

  1. Row Level Security sur toutes les tables du schéma public. En production elle était déjà active partout
     (vérifié le 07/12/2026), mais aucune migration ne le disait : une base reconstruite depuis le dépôt aurait eu
     une cinquantaine de tables lisibles avec la clé anon, qui est publique dans l'application. Les lignes
     explicites ci dessous rendent le dépôt fidèle, la boucle finale couvre toute table créée hors migration.
  2. Retrait des droits anon et authenticated sur les tables de jetons. Elles n'ont aucune politique RLS et ne sont
     lues que par le backend (clé service) : la RLS les protège déjà, ce retrait ajoute une seconde barrière si une
     politique était un jour ajoutée par erreur.
  3. Déclencheur d'événement : toute nouvelle table du schéma public reçoit la RLS à sa création. Sans politique, elle
     est fermée à anon et authenticated ; il faut écrire la politique pour l'ouvrir, jamais l'inverse.
  Idempotent : peut être rejoué sans effet.
*/

alter table if exists public.actions_appareil_mobile enable row level security;
alter table if exists public.agents_administrateurs enable row level security;
alter table if exists public.agents_prompts_utilisateur enable row level security;
alter table if exists public.audits_chapitre enable row level security;
alter table if exists public.audits_hebdomadaires_corrections enable row level security;
alter table if exists public.audits_matiere enable row level security;
alter table if exists public.audits_matiere_chunks enable row level security;
alter table if exists public.audits_programme enable row level security;
alter table if exists public.bibliotheque_emplacements_programme enable row level security;
alter table if exists public.bibliotheque_publique enable row level security;
alter table if exists public.bibliotheque_publique_categories enable row level security;
alter table if exists public.bibliotheque_publique_classes enable row level security;
alter table if exists public.bibliotheque_publique_pays enable row level security;
alter table if exists public.cascades_supervision enable row level security;
alter table if exists public.chapitres enable row level security;
alter table if exists public.classement_transversal_items enable row level security;
alter table if exists public.classements_transversaux enable row level security;
alter table if exists public.codes_partage_dossiers enable row level security;
alter table if exists public.comportement_public_activations enable row level security;
alter table if exists public.comportements_etudiants enable row level security;
alter table if exists public.comportements_publics enable row level security;
alter table if exists public.confirmations_mcp_espace enable row level security;
alter table if exists public.contenu_legal enable row level security;
alter table if exists public.contenus_par_matiere enable row level security;
alter table if exists public.corrections_pedagogiques enable row level security;
alter table if exists public.demandes_dossiers_catalogue_public enable row level security;
alter table if exists public.documents_catalogue_public enable row level security;
alter table if exists public.documents_dossier_designe enable row level security;
alter table if exists public.documents_programme enable row level security;
alter table if exists public.dossiers_bibliotheque enable row level security;
alter table if exists public.dossiers_catalogue_public enable row level security;
alter table if exists public.dossiers_publics_attaches enable row level security;
alter table if exists public.examen_chapitres enable row level security;
alter table if exists public.examens_programme enable row level security;
alter table if exists public.exercices_programme enable row level security;
alter table if exists public.fichiers_dossier_designe enable row level security;
alter table if exists public.fichiers_dossiers_bibliotheque enable row level security;
alter table if exists public.fichiers_dossiers_catalogue_public enable row level security;
alter table if exists public.historique_ecritures_programme enable row level security;
alter table if exists public.matieres enable row level security;
alter table if exists public.miroirs_dossiers_partages enable row level security;
alter table if exists public.miroirs_dossiers_publics enable row level security;
alter table if exists public.notions enable row level security;
alter table if exists public.outils_retenus_conversation enable row level security;
alter table if exists public.plugin_telechargements enable row level security;
alter table if exists public.plugins_programme enable row level security;
alter table if exists public.programmes enable row level security;
alter table if exists public.rattachements_par_matiere enable row level security;
alter table if exists public.signalements_bibliotheque enable row level security;

do $$
declare t record;
begin
  for t in
    select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
    where n.nspname = 'public' and c.relkind in ('r', 'p') and not c.relrowsecurity
  loop
    execute format('alter table public.%I enable row level security', t.relname);
  end loop;
end $$;

do $$
declare n text;
begin
  foreach n in array array[
    'connexions_notion',
    'connexions_oauth',
    'notion_oauth_clients',
    'notion_oauth_temp',
    'oauth_temp',
    'higgsfield_oauth_connections',
    'higgsfield_oauth_temp',
    'platform_mcp_oauth_connections',
    'platform_mcp_oauth_temp',
    'mcp_personnalises',
    'mcp_personnalises_oauth_connections',
    'mcp_personnalises_oauth_temp',
    'netlify_mcp_tokens',
    'render_mcp_tokens',
    'vercel_mcp_tokens',
    'appareils_mobiles_push_tokens'
  ] loop
    if to_regclass('public.' || n) is not null then
      execute format('revoke all on table public.%I from anon, authenticated', n);
    end if;
  end loop;
end $$;


create or replace function public.activer_rls_automatiquement()
returns event_trigger
language plpgsql
security definer
set search_path = pg_catalog
as $fn$
declare cmd record;
begin
  for cmd in
    select * from pg_event_trigger_ddl_commands()
    where command_tag in ('CREATE TABLE', 'CREATE TABLE AS', 'SELECT INTO') and schema_name = 'public'
  loop
    execute format('alter table %s enable row level security', cmd.object_identity);
  end loop;
end;
$fn$;

drop event trigger if exists classinus_rls_automatique;
create event trigger classinus_rls_automatique
  on ddl_command_end
  when tag in ('CREATE TABLE', 'CREATE TABLE AS', 'SELECT INTO')
  execute function public.activer_rls_automatiquement();
