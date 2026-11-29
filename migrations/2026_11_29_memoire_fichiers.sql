/*
Mémoire en fichiers (29/11/2026, demande de Bourama).

La mémoire d'un utilisateur n'est plus un JSON libre rangé par catégorie et
sous-catégorie (table memoire_eleve, contenu imbriqué sur trois niveaux ou
plus). Elle est maintenant faite de FICHIERS, comme la mémoire de Claude :
un fichier a un nom, un résumé d'une ligne, et une liste de faits courts à
plat, un fait par ligne, sans aucune imbrication.

Quatre rubriques fixes :
  vous      : exactement deux fichiers, Profil et Préférences.
  sujets    : un fichier par thème (faits durables sur la personne).
  domaines  : un fichier par engagement en cours (statut, échéances).
  projets   : un DOSSIER par projet, avec des fichiers dedans.

Clés : dossier_cle et nom_cle sont les noms normalisés (minuscules, sans
accents, tirets), qui servent à retrouver un fichier même si le modèle
l'écrit autrement ("Prépa MP" et "prepa mp" désignent le même fichier).
dossier et nom gardent l'écriture d'origine, affichée à l'utilisateur. Chaîne
vide, jamais NULL, pour "pas de dossier" (deux NULL ne sont jamais égaux dans
une contrainte unique Postgres).

Compte supprimé : la clé étrangère vers auth.users est en ON DELETE CASCADE,
la table figure aussi dans core/purge_compte.py et dans l'export de
api/profiles.py (règle du dépôt).

L'ancienne table memoire_eleve n'est PAS supprimée ici : ses lignes sont
converties par memoire_convertir_ancienne() (appelée en fin de fichier, et
rejouable sans risque : elle n'écrase jamais un fichier déjà converti). Quand
la conversion est vérifiée, appliquer
migrations/2026_11_29_memoire_fichiers_nettoyage.sql.
*/

create table if not exists public.memoire_fichiers (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  rubrique text not null check (rubrique in ('vous', 'sujets', 'domaines', 'projets')),
  dossier text not null default '',
  dossier_cle text not null default '',
  nom text not null,
  nom_cle text not null,
  description text not null default '',
  lignes jsonb not null default '[]'::jsonb check (jsonb_typeof(lignes) = 'array'),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, rubrique, dossier_cle, nom_cle),
  check (rubrique = 'projets' or dossier_cle = ''),
  check (rubrique <> 'projets' or dossier_cle <> ''),
  check (nom_cle <> '')
);
comment on table public.memoire_fichiers is
  'Mémoire de l''utilisateur en fichiers (29/11/2026). Un fichier = un nom, un résumé, une liste de faits à plat. Voir core/memoire_eleve.py.';
comment on column public.memoire_fichiers.lignes is
  'Tableau JSON de textes, un fait court par élément. Jamais d''objet ni de tableau imbriqué.';
comment on column public.memoire_fichiers.description is
  'Résumé d''une ligne de ce que contient le fichier, réécrit à chaque écriture. C''est ce que le modèle voit dans le sommaire.';
alter table public.memoire_fichiers enable row level security;

/* Normalisation d'un nom : même règle que cle() dans core/memoire_eleve.py. */
create or replace function public.memoire_cle(texte text)
returns text
language sql
immutable
set search_path = public
as $fn$
  select left(
    trim(both '-' from regexp_replace(
      lower(translate(
        translate(coalesce(texte, ''), 'ÀÁÂÃÄÅÇÈÉÊËÌÍÎÏÑÒÓÔÕÖÙÚÛÜÝ', 'AAAAAACEEEEIIIINOOOOOUUUUY'),
        'àáâãäåçèéêëìíîïñòóôõöùúûüýÿœæ', 'aaaaaaceeeeiiiinooooouuuuyy'
      )),
      '[^a-z0-9]+', '-', 'g'
    )),
    80
  )
$fn$;

/*
"projets_en_cours" devient "Projets en cours". Les anciens noms de catégories
sont sans accents (normalisés à l'époque) : les mots les plus courants sont
remis avec leurs accents pour que les fichiers convertis s'affichent bien.
*/
create or replace function public.memoire_libelle(cle text)
returns text
language plpgsql
immutable
set search_path = public
as $fn$
declare
  t text := btrim(regexp_replace(coalesce(cle, ''), '[_\-]+', ' ', 'g'));
  paire text[];
begin
  foreach paire slice 1 in array array[
    ['scolarite', 'scolarité'], ['acces', 'accès'], ['sante', 'santé'], ['etudes', 'études'],
    ['etablissement', 'établissement'], ['matieres', 'matières'], ['identite', 'identité'],
    ['preferences', 'préférences'], ['competences', 'compétences'], ['experience', 'expérience'],
    ['experiences', 'expériences'], ['equipe', 'équipe'], ['reseaux', 'réseaux']
  ] loop
    t := regexp_replace(t, '\y' || paire[1] || '\y', paire[2], 'gi');
  end loop;
  return upper(left(t, 1)) || substr(t, 2);
end
$fn$;

/*
Aplatit un contenu JSON libre en lignes de texte, sans aucune perte :
  valeur simple            : "Libellé : valeur"
  liste de textes          : "Libellé : a, b, c"
  objet                    : ses champs, le libellé du parent devenant le préfixe
                             ("Maths, chapitre en cours : Suites")
  liste d'objets           : chaque objet aplati avec le même préfixe
*/
create or replace function public.memoire_aplatir(v jsonb, prefixe text default '')
returns text[]
language plpgsql
immutable
set search_path = public
as $fn$
declare
  resultat text[] := '{}';
  cle text;
  val jsonb;
  elt jsonb;
  texte text;
  simples text[] := '{}';
  nouveau text;
begin
  case jsonb_typeof(v)
    when 'object' then
      for cle, val in select key, value from jsonb_each(v) loop
        if prefixe = '' then
          nouveau := public.memoire_libelle(cle);
        else
          nouveau := prefixe || ', ' || lower(public.memoire_libelle(cle));
        end if;
        resultat := resultat || public.memoire_aplatir(val, nouveau);
      end loop;
    when 'array' then
      for elt in select value from jsonb_array_elements(v) loop
        if jsonb_typeof(elt) in ('string', 'number', 'boolean') then
          texte := case when jsonb_typeof(elt) = 'boolean'
                        then case when elt = 'true'::jsonb then 'oui' else 'non' end
                        else elt #>> '{}' end;
          if btrim(texte) <> '' then
            simples := simples || btrim(texte);
          end if;
        else
          resultat := resultat || public.memoire_aplatir(elt, prefixe);
        end if;
      end loop;
      if cardinality(simples) > 0 then
        if prefixe = '' then
          resultat := simples || resultat;
        else
          resultat := array[prefixe || ' : ' || array_to_string(simples, ', ')] || resultat;
        end if;
      end if;
    when 'string', 'number', 'boolean' then
      texte := case when jsonb_typeof(v) = 'boolean'
                    then case when v = 'true'::jsonb then 'oui' else 'non' end
                    else v #>> '{}' end;
      if btrim(texte) <> '' then
        resultat := array[case when prefixe = '' then btrim(texte) else prefixe || ' : ' || btrim(texte) end];
      end if;
    else
      null;
  end case;
  return resultat;
end
$fn$;

/*
Convertit les lignes de memoire_eleve en fichiers. p_user : un seul
utilisateur, ou tous si NULL. Rejouable : un fichier déjà présent n'est jamais
écrasé. Renvoie le nombre de fichiers créés.

Règles de rangement :
  identite                      : vous / Profil
  preferences                   : vous / Préférences
  projets (et projets.xxx)      : projets / un dossier par premier niveau de
                                  sous-catégorie, un fichier par niveau suivant
                                  (ou "Général")
  toute autre catégorie         : sujets / un fichier par catégorie, ses
                                  sous-catégories deviennent le début des lignes
*/
create or replace function public.memoire_convertir_ancienne(p_user uuid default null)
returns integer
language plpgsql
set search_path = public
as $fn$
declare
  n integer;
begin
  insert into public.memoire_fichiers
    (user_id, rubrique, dossier, dossier_cle, nom, nom_cle, description, lignes, created_at, updated_at)
  with brut as (
    select m.user_id, m.categorie, m.sous_categorie, m.contenu, m.description, m.created_at, m.updated_at,
           split_part(m.categorie, '.', 1) as cat1,
           nullif(substr(m.categorie, length(split_part(m.categorie, '.', 1)) + 2), '') as cat_reste
    from public.memoire_eleve m
    where (p_user is null or m.user_id = p_user)
      and exists (select 1 from auth.users u where u.id = m.user_id)
  ),
  rang as (
    select b.*,
           case when cat1 in ('identite', 'preferences') then 'vous'
                when cat1 = 'projets' then 'projets'
                else 'sujets' end as rubrique,
           concat_ws('.', cat_reste, nullif(sous_categorie, '')) as reste
    from brut b
  ),
  cible as (
    select r.*,
           case when rubrique = 'projets'
                then coalesce(nullif(public.memoire_libelle(split_part(reste, '.', 1)), ''), 'Général')
                else '' end as dossier_aff,
           case rubrique
             when 'vous' then case cat1 when 'identite' then 'Profil' else 'Préférences' end
             when 'projets' then coalesce(
                    nullif(public.memoire_libelle(replace(substr(reste, length(split_part(reste, '.', 1)) + 2), '.', ' ')), ''),
                    'Général')
             else public.memoire_libelle(cat1) end as nom_aff,
           case when rubrique = 'projets' then ''
                else coalesce((
                  select string_agg(case when i = 1 then public.memoire_libelle(seg)
                                         else lower(public.memoire_libelle(seg)) end, ', ' order by i)
                  from unnest(string_to_array(reste, '.')) with ordinality as t(seg, i)
                  where seg <> ''
                ), '') end as prefixe
    from rang r
  ),
  cles as (
    select c.*,
           case when rubrique = 'projets' then public.memoire_cle(dossier_aff) else '' end as dossier_cle_c,
           public.memoire_cle(nom_aff) as nom_cle_c,
           row_number() over (
             partition by user_id, rubrique, dossier_aff, nom_aff
             order by (sous_categorie <> ''), sous_categorie, categorie
           ) as ordre
    from cible c
  ),
  eclate as (
    select k.user_id, k.rubrique, k.dossier_aff, k.dossier_cle_c, k.nom_aff, k.nom_cle_c, k.ordre, x.ligne, x.pos
    from cles k,
         lateral unnest(public.memoire_aplatir(k.contenu, k.prefixe)) with ordinality as x(ligne, pos)
  ),
  lignes_agg as (
    select user_id, rubrique, dossier_cle_c, nom_cle_c,
           max(dossier_aff) as dossier_aff, max(nom_aff) as nom_aff,
           jsonb_agg(
             left(regexp_replace(ligne, '\s*(' || chr(8212) || '|-{2,})\s*', ', ', 'g'), 600)
             order by ordre, pos
           ) as lignes
    from eclate
    where btrim(ligne) <> ''
    group by user_id, rubrique, dossier_cle_c, nom_cle_c
  ),
  meta as (
    select user_id, rubrique, dossier_cle_c, nom_cle_c,
           (array_agg(description order by (sous_categorie = '') desc, updated_at desc))[1] as description,
           min(created_at) as cree, max(updated_at) as maj
    from cles
    group by user_id, rubrique, dossier_cle_c, nom_cle_c
  )
  select a.user_id, a.rubrique, a.dossier_aff, a.dossier_cle_c, a.nom_aff, a.nom_cle_c,
         left(regexp_replace(coalesce(me.description, ''), '\s*(' || chr(8212) || '|-{2,})\s*', ', ', 'g'), 300),
         a.lignes, me.cree, me.maj
  from lignes_agg a
  join meta me using (user_id, rubrique, dossier_cle_c, nom_cle_c)
  where a.nom_cle_c <> ''
    and (a.rubrique <> 'projets' or a.dossier_cle_c <> '')
  on conflict (user_id, rubrique, dossier_cle, nom_cle) do nothing;

  get diagnostics n = row_count;
  return n;
end
$fn$;

revoke execute on function public.memoire_convertir_ancienne(uuid) from public, anon, authenticated;

select public.memoire_convertir_ancienne();
