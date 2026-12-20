/* 20/12/2026, demande de Bourama :
   1. Gemini 4 Argon est retire : Google ne le propose plus. Il est masque (actif = false, la ligne reste, comme
      Gemini 3.5 Flash-Lite) et sort du classement par specialite.
   2. Les Mistral s'affichent au selecteur, tous servis par OpenRouter (rien dans le code) :
        Mistral 5 Flash      groupe 2 (Puissant)
        Mistral 5 Nano       groupe 3 (Avance)
        Mistral Large 4      groupe 4 (Standard)
      Palier et niveau suivent le groupe (2 max/4, 3 premium/3, 4 pro/2), comme chez Gemini.
      Les noms de puissance viennent de textes_modeles_llm (puissance_groupe_<n>).
   Le script peut etre rejoue sans risque. */

UPDATE public.modeles_llm
   SET actif = false, specialites = '{}', rangs_specialites = '{}'::jsonb, updated_at = now()
 WHERE modele_id = 'gemini-4-argon';

UPDATE public.fournisseurs_llm
   SET bientot = false, reserve_abonnement = false, updated_at = now()
 WHERE distributeur = 'mistral';

UPDATE public.modeles_llm
   SET actif = true, bientot = false, reserve_abonnement = false, groupe = 4, palier = 'pro', niveau = 2, updated_at = now()
 WHERE modele_id = 'mistral-large-4';

INSERT INTO public.modeles_llm
  (distributeur, palier, niveau, modele_id, label, actif, bientot, groupe, reserve_abonnement, modele_id_openrouter, openrouter_seul)
SELECT v.distributeur, v.palier, v.niveau, v.modele_id, v.label, true, false, v.groupe, false, v.slug, true
  FROM (VALUES
    ('mistral', 'max',     4, 'mistral-5-flash', 'Mistral 5 Flash', 2, 'mistralai/mistral-5-flash'),
    ('mistral', 'premium', 3, 'mistral-5-nano',  'Mistral 5 Nano',  3, 'mistralai/mistral-5-nano')
  ) AS v(distributeur, palier, niveau, modele_id, label, groupe, slug)
 WHERE NOT EXISTS (SELECT 1 FROM public.modeles_llm m WHERE m.modele_id = v.modele_id);
