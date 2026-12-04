# Limites de l'exécution de code (délai d'une commande, téléchargement)

État au 4 décembre 2026 : code poussé sur `staging` (commit 54257d1), migration appliquée sur les deux bases (prod `ljrbwwmiainrjirymmak` et staging `prchrczmcoqngesbzzfi`). Pas encore dans `main`.

## Fait
- Une commande peut durer 180 s (avant 60 s). Plafond tenu par la base (contrainte), plus de valeur en dur dans le code.
- Téléchargement d'un fichier produit : 120 s et 100 Mo (avant 60 s et 50 Mo).
- Délai de l'appel vers l'exécution de code : 300 s (avant 180 s), pour tenir démarrage de la boîte (60 s) + commande (180 s) + marge.
- Consigne de l'IA et guides Word, PowerPoint, Excel, PDF (FR et EN) mis à jour : « 3 minutes ».
- Migration : `migrations/2026_12_04_execution_code_delais_telechargement.sql` (réexécutable, ne fait que desserrer).

## Choix et raisons
- E2B laisse 60 s par défaut sans plafond ; les outils d'agents de code proposent 2 minutes par défaut et 10 minutes au maximum. 180 s reste prudent pour la réservation de budget.
- 100 Mo et non plus : le serveur garde tout le fichier en mémoire avant de l'envoyer (et fait un ZIP si plusieurs fichiers), donc un gros fichier pèse sur la mémoire du serveur.
- Le stockage des fichiers produits est Cloudflare R2, sans la limite de 50 Mo de Supabase.

## Reste à faire
1. Tester sur staging : une commande de 2 minutes, le téléchargement d'un fichier de 80 Mo.
2. Fusionner `staging` dans `main` quand c'est validé. Avant la fusion, la prod garde de fait 60 s de commande (l'ancien code plafonne lui-même) même si la base dit 180.
3. Vérifier la mémoire du serveur (Coolify) si des fichiers proches de 100 Mo sont téléchargés souvent.

## Autres limites vues, non modifiées
- Plafonds de minutes par jour et par mois : par utilisateur, mais 1 000 000 et 10 000 000 minutes, donc sans effet réel. Seul le budget global (100 $ par mois, plafond imposé par la base) protège.
- Fichier lu ou modifié : 1 Mo. Résultat affiché : 20 000 caractères. 10 000 caractères par commande.
