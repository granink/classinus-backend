# Modèles en vitrine branchés sur OpenRouter (19/12/2026)

Demande de Bourama : brancher sur OpenRouter les modèles qui sont en vitrine dans le sélecteur, sans rien changer pour les utilisateurs (ils restent verrouillés, même clic qu'avant).

## Fait
- Migration `migrations/2026_12_19_vitrine_openrouter.sql`, appliquée en production et en staging le 19/12.
- 8 modèles rangés dans la base, tous éteints (`actif = false`) : le serveur ne les envoie jamais au sélecteur, donc la vitrine du frontend n'a pas bougé.
- 6 fournisseurs ajoutés (Perplexity, Moonshot AI, Mistral AI, Amazon, MiniMax, ByteDance), sans modèle actif : ils n'apparaissent ni dans la liste d'attente ni sur la page des abonnements. Clé lue par `OPENROUTER_API_KEY_5`.
- Noms OpenRouter vérifiés sur les pages openrouter.ai : perplexity/sonar, moonshotai/kimi-k3.1-pro, mistralai/mistral-large-4-0, qwen/qwen4-max, amazon/ergo-1.0, minimax/minimax-m4, minimax/minimax-m3.1-flash, bytedance-seed/seed-2-1-turbo.

## Pas fait, à décider
- Qwen 4 petit (35B) : nom OpenRouter confirmé (qwen/qwen4-35b-a3b) mais la base n'accepte qu'un modèle par fournisseur et par groupe, et Alibaba a déjà le groupe 4 (Qwen 3.8 27B) et le groupe 5 (Qwen 3.8 Flash Next).
- Doubao Seed 2.1 Pro : introuvable sur OpenRouter (seul Seed 2.1 Turbo existe).
- Le serveur de production n'a pas été vérifié après redéploiement.

## Pour en débloquer un
`UPDATE public.modeles_llm SET actif = true WHERE modele_id = '<id>';` Le frontend masque alors le doublon de la vitrine. Attention : il devient un vrai modèle verrouillé, donc le clic ouvre la liste d'attente au lieu du clic vitrine.
