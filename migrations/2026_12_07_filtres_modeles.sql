/* 07/12/2026, demande de Bourama : filtres en haut du panneau des modeles (specialite, puissance, disponible).
   Cette migration AJOUTE seulement : rien n'est supprime ni modifie, les anciennes versions de l'application ne voient aucune difference.
   Elle est appliquee sur staging et production. Tout texte affiche vit ici, en francais et en anglais, et se change sans toucher au code. */

/* Specialites de chaque modele : liste d'identifiants (code, design, redaction, ...). Vide au depart, le classement se fait ensuite
   modele par modele, et un modele peut avoir plusieurs specialites. */
alter table public.modeles_llm add column if not exists specialites text[] not null default '{}';
comment on column public.modeles_llm.specialites is 'Specialites du modele (identifiants de la cle specialites_ordre de textes_modeles_llm). Plusieurs possibles, vide au depart.';

insert into public.textes_modeles_llm (cle, langue, texte)
select v.cle, v.langue, v.texte
from (values
  /* Ordre des onglets de specialite, identifiants separes par une barre verticale. Un identifiant sans nom ci-dessous n'est pas affiche. */
  ('specialites_ordre','fr','code|design|redaction|recherche|maths|rapide|agents'),
  ('specialites_ordre','en','code|design|redaction|recherche|maths|rapide|agents'),
  ('specialite_code','fr','Code'),('specialite_code','en','Code'),
  ('specialite_design','fr','Design'),('specialite_design','en','Design'),
  ('specialite_redaction','fr','Rédaction'),('specialite_redaction','en','Writing'),
  ('specialite_recherche','fr','Recherche et analyse'),('specialite_recherche','en','Research and analysis'),
  ('specialite_maths','fr','Maths et raisonnement'),('specialite_maths','en','Math and reasoning'),
  ('specialite_rapide','fr','Rapide au quotidien'),('specialite_rapide','en','Fast for everyday use'),
  ('specialite_agents','fr','Agents et outils'),('specialite_agents','en','Agents and tools'),
  /* Noms de puissance, du groupe 1 (le plus puissant) au groupe 5 (le plus leger). */
  ('puissance_groupe_1','fr','Élite'),('puissance_groupe_1','en','Elite'),
  ('puissance_groupe_2','fr','Puissant'),('puissance_groupe_2','en','Powerful'),
  ('puissance_groupe_3','fr','Avancé'),('puissance_groupe_3','en','Advanced'),
  ('puissance_groupe_4','fr','Standard'),('puissance_groupe_4','en','Standard'),
  ('puissance_groupe_5','fr','Basique'),('puissance_groupe_5','en','Basic'),
  /* Textes des onglets. */
  ('filtre_tous','fr','Tous'),('filtre_tous','en','All'),
  ('filtre_disponible','fr','Disponible'),('filtre_disponible','en','Available'),
  ('filtre_aucun_resultat','fr','Aucun modèle ne correspond à ce filtre'),('filtre_aucun_resultat','en','No model matches this filter'),
  ('filtre_aria_specialites','fr','Filtrer par spécialité'),('filtre_aria_specialites','en','Filter by specialty'),
  ('filtre_aria_puissances','fr','Filtrer par puissance'),('filtre_aria_puissances','en','Filter by power')
) as v(cle, langue, texte)
where not exists (select 1 from public.textes_modeles_llm x where x.cle = v.cle and x.langue = v.langue);
