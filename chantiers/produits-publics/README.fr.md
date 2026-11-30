# Chantier : produits publics (backend)

Branche : `feat/produits-publics` (classinus-backend et classinus-frontend, même nom). Demandé par Bourama le 28/11/2026.
Détail complet, décisions et reste à faire : `chantiers/produits-publics/etat.md` dans le dépôt classinus-frontend. Référence technique : [docs/chantiers/produits-publics/README.fr.md](../../docs/chantiers/produits-publics/README.fr.md).

## Décisions (ne pas les rouvrir sans lui demander)

1. Tout compte connecté publie, en ligne tout de suite, sans validation.
2. Images : envoyées par le créateur ET capture automatique du site (les deux).
3. Entrée dans le menu principal de l'appli.
4. Bouton Signaler sur chaque page produit, et retrait par lui (administrateur) : `POST /api/produits-publics/{id}/retirer-admin` ou le traitement des signalements.
5. Page publique du produit rendue côté serveur pour que Google la lise.
6. Travail sur une branche de test, pas dans `main` ; poussé tel quel le 28/11.

## Fait (28/11/2026)

- Table `produits_publics` et colonne `signalements_bibliotheque.produit_public_id`, appliquées sur la base de STAGING seulement (projet prchrczmcoqngesbzzfi).
- Logique, routes, envoi d'images, capture automatique (bureau puis téléphone, chaque requête contrôlée contre les adresses internes), type de signalement, retrait administrateur, purge du compte, export des données, limites dans un seul fichier de réglages.
- 18 tests qui passent (`test_produits_publics.py`), tests i18n qui passent, messages d'erreur français et anglais.
- L'insertion d'un signalement n'envoie plus les champs vides : la table de staging n'a pas les colonnes `type_emplacement` ni `emplacement_id`, donc tout signalement échouait. À vérifier aussi en production.
- 29/11/2026 : étiquettes proposées à partir de celles qui existent, pays facultatif, filtres par plusieurs étiquettes et par pays (`GET /filtres`), colonne `pays` (migration `2026_11_29_produits_publics_pays.sql`, appliquée sur staging et sur production). 25 tests passent.

## À faire

- Tester la capture avec le vrai navigateur du serveur Coolify (jamais testée ici : pas de Chromium dans l'environnement de travail). Vérifier que le navigateur et ses bibliothèques système sont dans l'image, et que la mémoire suffit pour deux captures en même temps.
- Vérifier que le dossier d'images R2 est lisible publiquement et que les adresses d'images fonctionnent pour Google (les images sont servies par l'adresse `get_public_url` du backend).
- Test de bout en bout sur staging : publier, envoyer, capturer, signaler, retirer, supprimer le compte (le dossier R2 doit disparaître).
- Plus tard, possible : étoiles, catégories (non demandé).
- Reste du frontend : voir `etat.md` du frontend (pages, formulaire, textes anglais, plan du site, pages Découvrir, docs).

## 29/11/2026, nom du produit dans l'adresse
- Colonne `slug` unique (migration `2026_11_29_produits_publics_slug.sql`, appliquée sur staging, à appliquer en production avec la table). Fixée à la publication, jamais changée au renommage. Lecture d'un produit par nom d'adresse ou, pour les anciens liens, par identifiant. Détail dans `chantiers/produits-publics/etat.md` du dépôt classinus-frontend.

## 29/11/2026, clics (demande de Bourama)
- Deux compteurs par produit, visibles par tout le monde sur la page du produit : clics sur le produit (page ouverte) et clics vers le site du créateur (bouton Visiter). Chaque clic compte, sans dédoublonnage.
- Colonnes `ouvertures_count` et `visites_site_count`, fonction `incrementer_clic_produit_public` (migration `2026_11_29_produits_publics_clics.sql`), route `POST /api/produits-publics/{id}/clic`. Migration appliquée sur la base de STAGING et sur la base de PRODUCTION (29/11/2026). Compteurs reportés sur `main` le 29/11/2026.
- Tests : `test_produits_publics.py` (34 qui passent), `test_i18n.py`. Non vérifié : un vrai clic de bout en bout sur staging.

## Correctifs après l'audit de la fusion (30/11/2026, dans `main`)

- Capture de site : chaque redirection est contrôlée avant d'être suivie (une adresse interne n'est plus atteignable par redirection). Vérifié avec un vrai navigateur.
- Une adresse retirée par un administrateur ne peut plus être republiée par le même compte (message en français et en anglais).
- Les images orphelines (rattachées à aucun produit, de plus de 24 h) sont effacées par compte après chaque image rangée, au plus une fois par heure. Les 24 h et 1 h sont un premier choix, à confirmer. Détail dans `docs/chantiers/produits-publics/README.fr.md`.
- Repli de l'adresse publique du serveur : `https://api.classinus.com` au lieu de l'ancien domaine Railway. Le service Railway « Classinus » n'a aucun domaine et son dernier déploiement a échoué le 14/10/2026 ; la production tourne sur Render (`clovis-backend`).
- Rien d'autre à faire côté backend pour l'audit.

## 30/11/2026, vie de la communauté, côté serveur (demande de Bourama)
- Écrit en entier : étoiles, commentaires avec j'aime et je n'aime pas, partages, tris, signalement d'un commentaire, `mon_etoile`, purge et export. Détail : [docs/chantiers/produits-publics/README.fr.md](../../docs/chantiers/produits-publics/README.fr.md).
- Repris dans `main` le 30/11/2026 (frontend, backend, puis base de production), seulement le travail communauté, pas le reste de `staging`. La migration `migrations/2026_11_30_produits_publics_communaute.sql` est appliquée sur staging et, en dernière étape, sur la production.
- Deux étoiles existaient sur le même produit (une sur `main`, une sur `travail-communaute`) : Bourama a décidé de garder celle de la branche. L'étoile produit de `main` (`EtoileProduit` côté frontend, variante de `_mes_etoiles` côté backend) est supprimée.
- Choix à faire confirmer : un compte suffit pour commenter un produit et le nom du créateur est toujours affiché (suite de « tous les profils sont publics ») ; le réglage « profil public » n'est pas touché.
- Vérifié : tests des produits (34 + 23), `test_i18n.py`, démarrage du serveur, même résultat avant et après sur les autres fichiers de test, migration jouée deux fois et scénarios (dont suppression de compte) sur une base temporaire locale.
