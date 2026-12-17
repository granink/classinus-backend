/* 17/12/2026, demande de Bourama : classement des modeles par specialite, du plus fort au moins fort, et nouvel ordre des
   specialites (Rapide au quotidien en premier). Pour changer un classement : modifier rangs_specialites (1 = le plus fort). */
alter table public.modeles_llm add column if not exists rangs_specialites jsonb not null default '{}'::jsonb;
comment on column public.modeles_llm.rangs_specialites is 'Rang du modele dans chaque specialite (1 = le plus fort), ex. {"code": 1}.';

with classement (modele_id, specialite, rang) as (values
  ('gemini-4-hydrogen','rapide',1),
  ('deepseek-v4-flash','rapide',2),
  ('claude-haiku-5-5','rapide',3),
  ('gpt-6-luna','rapide',4),
  ('glm-5.3-flash','rapide',5),
  ('qwen3.8-flash-next','rapide',6),
  ('gemini-4-carbon','redaction',1),
  ('claude-opus-5-5','redaction',2),
  ('gemini-4-argon','redaction',3),
  ('gemini-4-neon','redaction',4),
  ('claude-fable-5-2','redaction',5),
  ('gpt-6.3-astra','redaction',6),
  ('gemini-4-hydrogen','redaction',7),
  ('claude-fable-5-2','recherche',1),
  ('gpt-6.3-astra','recherche',2),
  ('gemini-4-neon','recherche',3),
  ('gemini-4-carbon','recherche',4),
  ('claude-opus-5-5','recherche',5),
  ('gpt-6.2-sol','recherche',6),
  ('gpt-6.3-astra','maths',1),
  ('claude-fable-5-2','maths',2),
  ('gemini-4-neon','maths',3),
  ('gemini-4-carbon','maths',4),
  ('claude-opus-5-5','maths',5),
  ('gpt-6.2-sol','maths',6),
  ('gpt-6.3-astra','code',1),
  ('claude-fable-5-2','code',2),
  ('claude-opus-5-5','code',3),
  ('gemini-4-neon','code',4),
  ('gemini-4-carbon','code',5),
  ('muse-wonder-1.0','code',6),
  ('gpt-6.2-sol','code',7),
  ('gpt-6.3-astra','design',1),
  ('muse-wonder-1.0','design',2),
  ('claude-fable-5-2','design',3),
  ('muse-spark-1.3','design',4),
  ('gpt-6.2-sol','design',5),
  ('gemini-4-neon','design',6),
  ('claude-opus-5-5','design',7),
  ('deepseek-v4-flash','design',8),
  ('gpt-6.3-astra','agents',1),
  ('gemini-4-neon','agents',2),
  ('claude-fable-5-2','agents',3),
  ('claude-opus-5-5','agents',4),
  ('gemini-4-carbon','agents',5),
  ('gpt-6.2-sol','agents',6),
  ('gemini-4-hydrogen','agents',7)
), par_modele as (
  select modele_id, jsonb_object_agg(specialite, rang) as rangs, array_agg(specialite) as specialites
  from classement group by modele_id
)
update public.modeles_llm m set rangs_specialites = p.rangs, specialites = p.specialites
from par_modele p where m.modele_id = p.modele_id;

update public.textes_modeles_llm set texte = 'rapide|redaction|recherche|maths|code|design|agents' where cle = 'specialites_ordre';
