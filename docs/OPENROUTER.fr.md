# OpenRouter : un interrupteur par fournisseur

Un seul adaptateur (`core/adaptateur_openrouter.py`) et une seule clé (`OPENROUTER_API_KEY`) servent tous les modèles disponibles chez OpenRouter. Rien n'est allumé par défaut.

## Deux usages

1. **Faire passer un fournisseur par OpenRouter, avec repli automatique.** Pour un modèle déjà au sélecteur, on renseigne son identifiant OpenRouter, puis on allume le fournisseur. Si OpenRouter refuse (clé, crédit, quota, modèle retiré), l'appel repart tout de suite par la route d'origine, sans erreur pour la personne, et OpenRouter est mis de côté 10 minutes.
2. **Ajouter un modèle servi seulement par OpenRouter.** Une ligne dans `modeles_llm`, sans toucher au code. Les niveaux d'effort viennent du catalogue OpenRouter.

## Réglages dans Supabase

Colonnes ajoutées par `migrations/2026_12_11_openrouter.sql` (rejouable sans risque) :

- `fournisseurs_llm.openrouter_actif` : l'interrupteur du fournisseur (éteint par défaut).
- `modeles_llm.modele_id_openrouter` : l'identifiant du modèle chez OpenRouter.
- `modeles_llm.openrouter_seul` : le modèle n'existe que chez OpenRouter.
- `modeles_llm.openrouter_fournisseur` : imposer un fournisseur chez OpenRouter (facultatif).

Allumer un fournisseur :

```sql
UPDATE public.modeles_llm SET modele_id_openrouter = '<identifiant OpenRouter>'
  WHERE modele_id = '<id du sélecteur>' AND modele_id_openrouter IS NULL;
UPDATE public.fournisseurs_llm SET openrouter_actif = true WHERE distributeur = '<fournisseur>';
```

Revenir en arrière : `UPDATE public.fournisseurs_llm SET openrouter_actif = false WHERE distributeur = '<fournisseur>';`

Le serveur relit cette configuration environ chaque minute : pas de redéploiement.

## Plusieurs clés

Les clés du serveur tournent entre elles (`core/rotation_cles_openrouter.py`) : d'abord celle désignée dans Supabase, puis `OPENROUTER_API_KEY`, `OPENROUTER_API_KEY_1`, `_2`, et ainsi de suite. Quand OpenRouter refuse une clé (limite gratuite, crédit épuisé, plafond, clé invalide), l'appel repart avec la suivante. OpenRouter compte la limite gratuite par compte : des clés d'un même compte la partagent.

## Modèle gratuit

Le modèle `openrouter/free` reste un cas à part : le modèle gratuit de conversation est choisi par Classinus (voir `core/modeles_gratuits_openrouter.py`).

## Fournisseurs servis par Vultr, Baseten ou la route propre de DeepSeek

L'interrupteur marche aussi pour les modèles servis seulement par Vultr ou Baseten (Qwen, GLM, NVIDIA, Muse) et pour DeepSeek, outils compris : OpenRouter passe d'abord, et l'appel repart sur Vultr, Baseten ou la route directe si OpenRouter refuse.
