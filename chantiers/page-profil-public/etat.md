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

## Reste à faire
- Appliquer la migration sur staging, vérifier, puis production.
- Exécuter les tests, vérifier en staging que l'ajout de GitHub marche de bout en bout.
- Anciens profils : leur adresse actuelle ne suit le nom qu'à leur prochain enregistrement du nom ou de la visibilité.
