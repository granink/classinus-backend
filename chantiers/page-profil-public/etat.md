# Page profil publique : état (serveur)

Demande de Bourama, 30/11/2026. Poussé tel quel sur la branche `feat/page-profil-public`, sans test préalable.

## Ce qui est voulu
- Page publique à l'adresse classinus.com/nom-de-la-personne, indexée par Google, seulement si la personne rend son profil public.
- Contenu : nom, photo, bio, GitHub, LinkedIn, WhatsApp, email, produits publiés. Rien n'est obligatoire.
- Tout se remplit dans la page Profil, jamais à l'inscription.
- GitHub : bouton « Se connecter avec GitHub ». Ça lit le vrai compte et connecte aussi l'application GitHub (un seul geste).
- L'adresse correspond toujours au nom affiché. Si le nom change, l'adresse change et l'ancienne renvoie vers la nouvelle.

## Fait dans ce dépôt
- Migration `migrations/2026_11_30_profil_public_page.sql` (NON APPLIQUÉE : à passer sur la base staging puis production) : 4 colonnes sur `profiles` (github_login, lien_linkedin, whatsapp, email_contact) et table `profils_slugs_anciens`.
- `core/config_profils_publics.py` : limites et liste des noms interdits comme adresse (pages du site, marque). À compléter chaque fois qu'une page est ajoutée à la racine du site.
- `core/profils_publics.py` : adresse au nom (sans accent, numéro si déjà pris), anciennes adresses, validation LinkedIn/WhatsApp/email, ajout de GitHub depuis la connexion, lecture publique.
- `api/profils_publics.py` : `GET /api/profils-publics/{slug}` (404 si non public), `GET /api/profils-publics` (liste pour le plan du site), `POST` et `DELETE /api/profils-publics/moi/github`.
- `api/profiles.py` : nouveaux champs acceptés et renvoyés au propriétaire ; l'adresse suit le nom ; impossible de rendre un profil public sans nom (code PROFIL_NOM_REQUIS_POUR_PUBLIER).
- `core/purge_compte.py` : la nouvelle table est vidée à la suppression du compte.
- `test_profils_publics.py` : tests de logique pure, ÉCRITS MAIS PAS EXÉCUTÉS.

## Décisions prises faute d'avis (à confirmer par Bourama)
- Retirer GitHub du profil ne déconnecte PAS l'application GitHub.
- Se connecter à GitHub depuis les applications n'ajoute pas GitHub au profil : seul le bouton du profil le fait.
- Un profil public doit avoir un nom (c'est lui qui forme l'adresse).
- Nom sans lettres latines (arabe, etc.) : l'adresse devient le début de l'identifiant du compte.
- Email et WhatsApp apparaissent en clair sur la page publique quand ils sont remplis.
- Les propositions « titre court », « bouton Me contacter » à la place de l'email, « code QR », « autres réseaux » ne sont PAS faites.

## Fait le 01/12/2026
- Migration appliquée et vérifiée sur la base staging (Classinus Staging). Production : PAS appliquée. La colonne email_contact existait déjà (vide partout), aucune donnée exposée.
- Tests exécutés : 19 sur 19 passent. Fichiers modifiés compilent. Route branchée dans api/main.py.
- Liste des adresses réservées complétée avec les dossiers publics du site (marque, logos-*, guide-*, etc.).

## Reste à faire
- Vérifier en staging, de bout en bout, l'ajout de GitHub (une fois le code fusionné dans staging).
- Anciens profils : leur adresse actuelle ne suit le nom qu'à leur prochain enregistrement du nom ou de la visibilité.

## Fait le 02/12/2026 : reprise dans main
- Les commits de la page profil ont été repris dans main (sans le reste de staging, qui a beaucoup divergé). Deux conflits résolus en gardant main : `api/main.py` (ajout de la route des profils seulement) et, côté site, `lib/erreurs.ts` et `app/sitemap.ts`.
- Migration `2026_11_30_profil_public_page.sql` appliquée et vérifiée sur la base de production (Classinus) : 4 colonnes sur `profiles`, table `profils_slugs_anciens` avec sécurité par ligne active, 48 profils intacts, aucune donnée exposée.
- Liste des noms réservés complétée avec les pages et fichiers de main arrivés après le départ de staging (communaute, perso, editeur, logos, icônes). À recompléter à chaque nouvelle page à la racine du site.
- Tests : 19 sur 19 passent. L'application démarre et expose les 3 routes `/api/profils-publics`.
- Les codes d'erreur des produits publics présents sur staging n'ont PAS été repris (ils ne font pas partie de la page profil).
