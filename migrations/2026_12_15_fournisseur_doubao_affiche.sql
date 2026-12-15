/*
15/12/2026, demande Bourama : afficher les modeles Doubao (ByteDance) dans le selecteur de modeles, meme s'ils ne
sont pas branches comme les autres. Ils s'affichent grises avec le verrou et ne se choisissent pas (modeles
reserves : jamais acceptes par modele_id_est_autorise). Aucun adaptateur n'existe pour eux, volontairement.

Pour les brancher plus tard : poser la cle DOUBAO_API_KEY dans le serveur, ecrire l'adaptateur, puis passer
reserve_abonnement a false ici (fournisseur et modeles).

Ordre (colonne ordre, unique) : 11, le dernier, car l'ordre est la hierarchie cumulative de deblocage, pas
l'ordre d'affichage du panneau (qui est dans le frontend, ORDRE_DISTRIBUTEURS_AFFICHAGE).

Rejouable sans risque (ON CONFLICT).
*/

INSERT INTO public.fournisseurs_llm (distributeur, ordre, bientot, reserve_abonnement, cle_api_requise, variable_cle_api, nom_affiche, baseten_actif, vultr_actif)
VALUES ('doubao', 11, true, true, true, 'DOUBAO_API_KEY', 'ByteDance', false, false)
ON CONFLICT (distributeur) DO UPDATE
SET ordre = EXCLUDED.ordre, bientot = true, reserve_abonnement = true, cle_api_requise = true,
    variable_cle_api = EXCLUDED.variable_cle_api, nom_affiche = EXCLUDED.nom_affiche,
    baseten_actif = false, vultr_actif = false, updated_at = now();

INSERT INTO public.modeles_llm (distributeur, palier, niveau, modele_id, label, actif, groupe, bientot, reserve_abonnement)
VALUES
  ('doubao', 'pro', 2, 'doubao-seed-2-1-turbo', 'Doubao Seed 2.1 Turbo', true, 4, true, true),
  ('doubao', 'premium', 3, 'doubao-seed-2-1-pro', 'Doubao Seed 2.1 Pro', true, 3, true, true)
ON CONFLICT (distributeur, palier) DO UPDATE
SET niveau = EXCLUDED.niveau, modele_id = EXCLUDED.modele_id, label = EXCLUDED.label, actif = true,
    groupe = EXCLUDED.groupe, bientot = true, reserve_abonnement = true, updated_at = now();
