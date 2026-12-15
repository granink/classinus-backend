# Modèles Doubao dans le sélecteur (15/12/2026)

Demande de Bourama : afficher les modèles Doubao dans le sélecteur de modèles, même s'ils ne sont pas branchés.

## Fait
- Base Supabase (projet Clovis/Classinus) : fournisseur `doubao` (nom affiché ByteDance, ordre 11, clé `DOUBAO_API_KEY`) et deux modèles, `doubao-seed-2-1-turbo` (palier pro, groupe 4) et `doubao-seed-2-1-pro` (palier premium, groupe 3). Tous marqués réservés (grisés avec verrou, jamais choisissables). Fichier : `migrations/2026_12_15_fournisseur_doubao_affiche.sql`.
- Frontend (staging) : logo `public/icones-fournisseurs/doubao.svg`, ajout dans `IconeFournisseur.tsx` et `reglagesReponse.ts` (ordre d'affichage et nom de repli).

## Reste à faire pour les brancher
1. Poser la clé `DOUBAO_API_KEY` sur le serveur.
2. Écrire l'adaptateur Doubao (API compatible OpenAI, Volcano Engine ou BytePlus ModelArk) dans le backend.
3. Passer `reserve_abonnement` à faux dans Supabase (fournisseur et modèles).
4. Ajouter Doubao aux listes de repli de `core/fournisseurs_llm.py` et `core/efforts_modeles.py` si besoin.
