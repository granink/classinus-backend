# Chantier OpenRouter

Branche : `feat/openrouter` (créée le 14/12/2026 à partir de `staging`). Demande de Bourama du 11/12/2026.

## Demande

Un seul adaptateur et une seule clé (`OPENROUTER_API_KEY`) pour tout modèle servi par OpenRouter. L'effort de réflexion, le fournisseur et le cache s'adaptent à chaque modèle tout seul. Une option Free qui fait répondre le modèle gratuit disponible à ce moment-là. Ajouter un modèle plus tard doit être ultra simple.

Décision du 11/12 : l'adaptateur gère les deux usages (modèle en plus dans le sélecteur ET route de remplacement avec repli), mais aucun nouveau modèle n'est ajouté pour l'instant.

## Ce qui est fait (poussé tel quel)

- `core/adaptateur_openrouter.py` : adaptateur unique. Effort envoyé en `reasoning.effort` selon ce que le catalogue OpenRouter dit du modèle, cache automatique pour Claude, fournisseur imposable par ligne Supabase, `reasoning_details` rendus entre deux appels d'outils, repli sur la route d'origine avec mise à l'écart de 10 minutes.
- `core/fournisseurs_llm.py` : lecture des colonnes, `slug_openrouter_route`, `envelopper_route_openrouter`, chemin texte seul `_stream_openrouter`, route prioritaire pour DeepSeek, visibilité des modèles "OpenRouter seul".
- `core/clients_outils_llm.py` : branchement dans la boucle d'agent.
- `core/efforts_modeles.py` : les efforts d'un modèle "OpenRouter seul" viennent du catalogue OpenRouter.
- `api/main.py` : préchauffage du catalogue au démarrage.
- `migrations/2026_12_11_openrouter.sql` : 4 colonnes, tout éteint par défaut, aucun modèle ajouté.
- `test_openrouter.py` : 50 tests sans réseau, tous verts quand le fichier est lancé seul.

## Tests

Les 50 tests passent seuls. Quand on lance toute la suite d'un coup, 5 de ces tests échouent à cause de `test_catalogue_vultr_sans_attente.py`, qui insère `core/` dans le chemin Python et crée une seconde copie des modules (même cause que 13 échecs déjà présents avant ce chantier). Aucun test existant n'a changé de résultat.

## Reste à faire

1. Documentation obligatoire : `docs/OPENROUTER.md` et `docs/OPENROUTER.fr.md`, plus l'index de `docs/README.md` et `docs/README.fr.md`.
2. Appliquer la migration sur Supabase staging et poser `OPENROUTER_API_KEY` sur le serveur de staging.
3. Test réel avec la vraie clé : effort (tous les niveaux), appel d'outil aller-retour avec Claude (reasoning_details), cache, `require_parameters`, repli après un refus.
4. Option Free : une ligne `fournisseurs_llm` `openrouter` avec son logo côté interface, une ligne de modèle avec le slug `openrouter/free`, les textes en français et en anglais, et un message clair (code d'erreur dans `core/erreurs.py`, français et anglais) quand la limite de requêtes du jour est atteinte.
5. Le sélecteur garde un seul modèle par couple (fournisseur, palier) : un nouveau modèle demande une case libre ou un nouveau fournisseur.
6. Avant la fusion dans `staging` ou `main` : supprimer ce dossier `chantiers/openrouter/`, puis supprimer la branche après la fusion.

## Etat au 18/12/2026

- Code de l'interrupteur sur main ET staging (meme comportement). Colonnes creees dans les deux bases Supabase (production et staging), interrupteur eteint partout.
- Noms OpenRouter enregistres (modele_id_openrouter) pour les 28 modeles du selecteur. Verifies sur les pages OpenRouter, sauf 6 deduits par le schema des noms : gpt-6-luna, grok-4.3, grok-build-0.1, glm-5.3, muse-spark-1.3 (confirme ensuite), muse-spark-open. Un nom faux ne casse rien : la requete repart sur la route d'origine.
- L'interrupteur marche aussi pour les modeles Vultr seul / Baseten seul (Qwen, GLM, NVIDIA, Muse) et pour DeepSeek, outils compris, avec repli sur leur route d'origine.
- Les 10 modeles en vitrine du frontend (lib/modelesVitrine.ts) ne sont pas encore des vrais modeles : a decider avec Bourama (les creer en "OpenRouter seul").
- Cles : OPENROUTER_API_KEY et OPENROUTER_API_KEY_1 a _5 sont dans Coolify (classinus-prod). Le code de l'interrupteur lit OPENROUTER_API_KEY.

