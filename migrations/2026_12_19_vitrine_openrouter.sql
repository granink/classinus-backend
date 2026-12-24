/*
19/12/2026, demande de Bourama : brancher sur OpenRouter les modèles qui sont en vitrine dans le sélecteur
(classinus-frontend, lib/modelesVitrine.ts), sans rien changer pour les utilisateurs.

Ce que fait cette migration : elle range chaque modèle en vitrine dans modeles_llm avec son nom OpenRouter, mais
ÉTEINT (actif = false). Le chargeur de configuration ignore un modèle éteint, donc il n'est jamais envoyé au
sélecteur : la vitrine du frontend reste telle quelle, verrouillée, avec le même clic qu'avant. Les 6 fournisseurs
ajoutés n'ont aucun modèle actif, donc rien n'apparaît non plus dans la liste d'attente ni sur la page des abonnements.

Pour passer un de ces modèles en vrai modèle verrouillé : UPDATE public.modeles_llm SET actif = true WHERE modele_id = '<id>';
(le frontend masque alors le doublon de la vitrine, qui se retire ensuite de lib/modelesVitrine.ts).

Noms OpenRouter lus sur les pages openrouter.ai le 19/12/2026. Qwen 4 petit (35B) (qwen/qwen4-35b-a3b, confirmé sur OpenRouter) n'est PAS rangé : la base n'accepte qu'un modèle par
fournisseur et par groupe, et les places Alibaba des groupes 4 et 5 sont prises par Qwen 3.8 (27B) et Qwen 3.8 Flash Next ;
à ranger quand Bourama aura décidé de la place.
Doubao Seed 2.1 Pro est absent : OpenRouter ne
propose que Seed 2.1 Turbo, pas de version Pro. Le script peut être rejoué sans risque.
*/

INSERT INTO public.fournisseurs_llm (distributeur, ordre, bientot, cle_api_requise, variable_cle_api, nom_affiche, reserve_abonnement, openrouter_actif)
SELECT v.distributeur, (SELECT COALESCE(MAX(ordre), 0) FROM public.fournisseurs_llm) + v.rang, true, true, 'OPENROUTER_API_KEY_5', v.nom, true, false
FROM (VALUES
  ('perplexity', 'Perplexity', 1),
  ('kimi', 'Moonshot AI', 2),
  ('mistral', 'Mistral AI', 3),
  ('amazon', 'Amazon', 4),
  ('minimax', 'MiniMax', 5),
  ('bytedance', 'ByteDance', 6)
) AS v(distributeur, nom, rang)
WHERE NOT EXISTS (SELECT 1 FROM public.fournisseurs_llm f WHERE f.distributeur = v.distributeur);

INSERT INTO public.modeles_llm (distributeur, modele_id, label, actif, bientot, reserve_abonnement, groupe, modele_id_openrouter, openrouter_seul)
SELECT v.distributeur, v.modele_id, v.label, false, true, true, v.groupe, v.slug, true
FROM (VALUES
  ('perplexity', 'sonar', 'Sonar', 4, 'perplexity/sonar'),
  ('kimi', 'kimi-k3.1-pro', 'Kimi K3.1 Pro', 2, 'moonshotai/kimi-k3.1-pro'),
  ('mistral', 'mistral-large-4', 'Mistral Large 4', 3, 'mistralai/mistral-large-4-0'),
  ('alibaba', 'qwen4-max', 'Qwen4-Max', 2, 'qwen/qwen4-max'),
  ('amazon', 'amazon-ergo-1.0', 'Amazon Ergo', 3, 'amazon/ergo-1.0'),
  ('minimax', 'minimax-m4', 'MiniMax M4', 2, 'minimax/minimax-m4'),
  ('minimax', 'minimax-m3.1-flash', 'MiniMax M3.1 Flash', 4, 'minimax/minimax-m3.1-flash'),
  ('bytedance', 'doubao-seed-2.1-turbo', 'Doubao Seed 2.1 Turbo', 4, 'bytedance-seed/seed-2-1-turbo')
) AS v(distributeur, modele_id, label, groupe, slug)
WHERE NOT EXISTS (SELECT 1 FROM public.modeles_llm m WHERE m.modele_id = v.modele_id);
