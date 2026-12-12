/*
11/12/2026, demande Bourama : nouveau fournisseur du selecteur, OpenRouter, avec un seul modele, le
routeur de modeles gratuits openrouter/free (il choisit au hasard un modele gratuit qui sait faire ce
que la requete demande, outils et images compris).

Cle : OPENROUTER_API_KEY, a poser dans le serveur (jamais dans le code). Sans cette cle, le fournisseur
disparait de la liste sans erreur, comme les autres.

Ordre (colonne ordre, unique) : 10, le dernier, car l'ordre est la hierarchie cumulative de deblocage :
un agent debloque a un fournisseur recoit aussi ceux qui le suivent, donc OpenRouter (gratuit) est
ouvert a tous les agents qui ont un fournisseur. Ce n'est pas l'ordre d'affichage du panneau, qui est
dans le frontend (ORDRE_DISTRIBUTEURS_AFFICHAGE).

Pas de Bientot : le modele est gratuit. Groupe 5 (tres bon marche, hors credit), palier essentiel.
Aucun interrupteur Baseten ou Vultr : OpenRouter n'a pas d'autre route.

Rejouable sans risque (ON CONFLICT).
*/

INSERT INTO public.fournisseurs_llm (distributeur, ordre, bientot, cle_api_requise, variable_cle_api, nom_affiche, baseten_actif, vultr_actif)
VALUES ('openrouter', 10, false, true, 'OPENROUTER_API_KEY', 'OpenRouter', false, false)
ON CONFLICT (distributeur) DO UPDATE
SET ordre = EXCLUDED.ordre, bientot = false, cle_api_requise = true,
    variable_cle_api = EXCLUDED.variable_cle_api, nom_affiche = EXCLUDED.nom_affiche,
    baseten_actif = false, vultr_actif = false, updated_at = now();

INSERT INTO public.modeles_llm (distributeur, palier, niveau, modele_id, label, actif, groupe)
VALUES ('openrouter', 'essentiel', 1, 'openrouter/free', 'Free Models Router', true, 5)
ON CONFLICT (distributeur, palier) DO UPDATE
SET niveau = EXCLUDED.niveau, modele_id = EXCLUDED.modele_id, label = EXCLUDED.label, actif = true,
    groupe = EXCLUDED.groupe, updated_at = now();
