/*
11/12/2026, demande Bourama : un adaptateur OpenRouter unique (core/adaptateur_openrouter.py), une seule
cle (OPENROUTER_API_KEY). Staging d'abord.

Cette migration ne change AUCUN comportement : elle ajoute des colonnes, toutes eteintes ou vides par
defaut, et n'ajoute aucun modele. Sans elle, ou une fois appliquee sans rien allumer, tout reste comme avant.
Le backend relit cette configuration environ chaque minute ; sans ces colonnes, il se comporte comme avant.
Le script peut etre rejoue sans risque (IF NOT EXISTS).

Deux usages (voir docs/OPENROUTER.fr.md) :

1. Ajouter un modele au selecteur, servi uniquement par OpenRouter (une seule requete, rien dans le code) :
     INSERT INTO public.modeles_llm
       (distributeur, palier, niveau, modele_id, label, actif, modele_id_openrouter, openrouter_seul)
     VALUES
       ('<fournisseur existant>', '<palier>', <niveau>, '<id du selecteur>', '<nom affiche>', true,
        '<slug OpenRouter, par exemple vendeur/modele>', true);
   Le selecteur garde UN modele par couple (fournisseur, palier) : il faut une case libre chez ce fournisseur,
   ou une nouvelle ligne dans fournisseurs_llm (par exemple 'openrouter' pour le Free, avec son logo cote
   interface) pour en creer une.
   Les niveaux d'effort proposes viennent du catalogue OpenRouter, rien a recopier dans efforts_modeles.py.
   Pour un modele Free : slug 'openrouter/free' (OpenRouter choisit lui-meme un modele gratuit disponible).
   Les textes visibles du modele (nom, description) vivent dans textes_modeles_llm, en francais et en anglais.

2. Faire passer un modele deja au selecteur par OpenRouter, avec repli automatique sur sa route d'origine :
     UPDATE public.modeles_llm SET modele_id_openrouter = '<slug OpenRouter>'
       WHERE modele_id = '<id du selecteur>' AND modele_id_openrouter IS NULL;
     UPDATE public.fournisseurs_llm SET openrouter_actif = true WHERE distributeur = '<fournisseur>';
   Pour revenir a la route d'origine :
     UPDATE public.fournisseurs_llm SET openrouter_actif = false WHERE distributeur = '<fournisseur>';

Imposer un fournisseur chez OpenRouter pour un modele (facultatif) :
     UPDATE public.modeles_llm
       SET openrouter_fournisseur = '{"order": ["<fournisseur>"], "allow_fallbacks": false}'::jsonb
       WHERE modele_id = '<id du selecteur>';
*/

ALTER TABLE public.fournisseurs_llm ADD COLUMN IF NOT EXISTS openrouter_actif boolean NOT NULL DEFAULT false;
ALTER TABLE public.modeles_llm ADD COLUMN IF NOT EXISTS modele_id_openrouter text;
ALTER TABLE public.modeles_llm ADD COLUMN IF NOT EXISTS openrouter_seul boolean NOT NULL DEFAULT false;
ALTER TABLE public.modeles_llm ADD COLUMN IF NOT EXISTS openrouter_fournisseur jsonb;

COMMENT ON COLUMN public.fournisseurs_llm.openrouter_actif IS 'true = les modeles de ce fournisseur qui ont un modele_id_openrouter passent par OpenRouter (cle OPENROUTER_API_KEY), avec repli auto vers leur route d''origine si OpenRouter refuse (cle, credit, quota, modele retire). Lu par le backend (cache environ 1 minute).';
COMMENT ON COLUMN public.modeles_llm.modele_id_openrouter IS 'Slug du modele chez OpenRouter, envoye a la place de modele_id. NULL = jamais servi par OpenRouter.';
COMMENT ON COLUMN public.modeles_llm.openrouter_seul IS 'true = modele servi UNIQUEMENT par OpenRouter (ajoute au selecteur, ouvert a tous des que la cle OPENROUTER_API_KEY existe). Demande modele_id_openrouter.';
COMMENT ON COLUMN public.modeles_llm.openrouter_fournisseur IS 'Preferences de fournisseur OpenRouter pour ce modele (objet JSON du champ provider de OpenRouter, par exemple order et allow_fallbacks). NULL = OpenRouter choisit.';
