# Modèles Doubao dans le sélecteur (15/12/2026)

Demande de Bourama : afficher les modèles Doubao dans le sélecteur de modèles, même s'ils ne sont pas branchés.

## Décision
Doubao passe par la vitrine du frontend (lib/modelesVitrine.ts dans classinus-frontend), comme les autres modèles non branchés. Rien dans la base Supabase, rien dans le backend. Une première version avec des lignes en base (fournisseur doubao) a été retirée des deux bases (Classinus et Classinus Staging) : elle ne s'affichait pas, car l'ordre du panneau est dans le frontend.

## Fait (main du frontend)
- Deux modèles en vitrine : Doubao Seed 2.1 Pro et Doubao Seed 2.1 Turbo, fournisseur ByteDance, logo ByteDance (public/icones-fournisseurs/bytedance.svg et public/logos-entreprises/bytedance.svg).
- Fournisseur bytedance ajouté à l'ordre du panneau (reglagesReponse.ts) et aux icônes (IconeFournisseur.tsx, IconeEntreprise.tsx).

## Pas fait
- Staging du frontend n'a pas la vitrine : les modèles n'y apparaissent pas tant que main n'y est pas fusionné.

## Pour les brancher plus tard
Clé DOUBAO_API_KEY sur le serveur, adaptateur backend, lignes fournisseurs_llm et modeles_llm dans Supabase, puis retirer les deux entrées de MODELES_VITRINE.
