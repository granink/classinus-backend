# Produits publics (backend)

[English version](README.md) · **Version française**

Chantier du 28 novembre 2026, demandé par Bourama : une nouvelle section « Produits » où toute personne connectée publie son produit (un site, une appli ou une plateforme). Chaque produit a une page publique indexée par Google, avec images, nom, accroche, description, type, étiquettes et un lien.

## Décisions

- **Qui publie.** Tout compte connecté, en ligne tout de suite, sans validation préalable.
- **Modération.** Retrait après un signalement (`signalements_bibliotheque`, type `produit_public`) ou directement par un administrateur (`POST /api/produits-publics/{id}/retirer-admin`). Un produit retiré garde sa ligne (`statut = 'retire'`, motif, date) et disparaît de toutes les routes publiques (404).
- **Images.** Envoyées par le créateur et/ou capturées automatiquement depuis le site (bureau puis téléphone). Rangées dans R2, bucket `images-publiques`, dossier `produits/<id du compte>/`. Chaque image est réencodée (JPEG, ou PNG si transparente) et réduite à 1800 px de large ; un logo est recadré en carré de 512 px.
- **Nom du créateur.** Toujours affiché (décision du 29/11/2026 : tous les profils sont publics).

## Limites (toutes dans `core/config_produits_publics.py`, modifiables par variable d'environnement)

20 produits publiés par compte, 8 images par produit, 8 Mo par image envoyée, 5 étiquettes, 12 captures par heure et par compte, 2 captures en même temps sur le serveur.

## Étiquettes, pays et filtres (29/11/2026)

- Étiquettes : texte libre, 5 au maximum, en minuscules. Le formulaire propose celles déjà utilisées par les autres (`GET /filtres`), donc la liste grandit toute seule.
- Pays : facultatif, 5 au maximum par produit, choisi par le créateur. Les valeurs viennent de la liste commune de la bibliothèque publique (`bibliotheque_publique_pays`) et un nouveau pays s'y ajoute. Colonne `pays` (migration `2026_11_29_produits_publics_pays.sql`).
- L'écran de la liste a un seul bouton « Filtres » qui contient les étiquettes et les pays. Plusieurs étiquettes réduisent la liste (le produit doit les avoir toutes), plusieurs pays l'élargissent (un seul suffit).
- `GET /filtres` est gardé en mémoire 60 secondes (`PRODUITS_PUBLICS_FILTRES_CACHE_S`) et relu dès qu'un produit est publié, modifié, supprimé ou retiré.

## Sécurité de la capture

Le navigateur sans fenêtre fait passer chaque requête (page, redirections, scripts, images) par `valider_url_externe` : une adresse qui vise le réseau interne est coupée. Les service workers et les WebSockets sont bloqués, les téléchargements refusés.

## Images orphelines (30/11/2026)

Une image qu'aucun produit du compte n'utilise (envoyée ou capturée puis abandonnée, ou pour un produit jamais publié) restait stockée jusqu'à la suppression du compte. `nettoyer_images_orphelines` (`core/images_produits_publics.py`) s'exécute maintenant après chaque image rangée : elle efface, dans le seul dossier du compte, les fichiers rattachés à aucun produit (produits retirés compris) et plus vieux que `IMAGES_ORPHELINES_DELAI_HEURES` (24 h). Une image récente est toujours gardée, donc un formulaire resté ouvert ne perd rien. Un compte est nettoyé au plus une fois par `IMAGES_ORPHELINES_INTERVALLE_S` (1 h), et un échec ne bloque jamais l'envoi. Les valeurs 24 h et 1 h sont un premier choix, à confirmer.

## Adresse publique du serveur (30/11/2026)

Le repli de `URL_BASE_PUBLIQUE` (`core/mcp_auth_public.py`) visait l'ancien domaine Railway, qui répond maintenant « introuvable ». Il vaut désormais `https://api.classinus.com`. En production, `URL_RESOURCE_SERVER_PUBLIC` reste prioritaire.

## Routes

`GET /api/produits-publics` (recherche `q`, `type_produit`, `etiquettes` répétable (le produit doit les avoir toutes) et `pays` (au moins un des pays), pagination `decalage` et `limite`), `GET /api/produits-publics/filtres` (étiquettes et pays utilisés par les produits publiés, avec leur nombre, plus la liste commune des pays), `GET /api/produits-publics/{id}`, `GET /api/produits-publics/mes-produits`, `POST` (publier), `PUT /{id}`, `DELETE /{id}`, `POST /images` (multipart, option `logo`), `POST /capture`. La liste et le détail ne demandent aucun compte.

## Clics (29/11/2026)

Deux compteurs par produit : `ouvertures_count` (page du produit ouverte) et `visites_site_count` (clic sur « Visiter », vers le site du créateur). Route `POST /api/produits-publics/{id ou nom d'adresse}/clic` avec `{"type": "ouverture"}` ou `{"type": "site"}`, accessible sans compte, limitée par adresse (`PRODUITS_PUBLICS_CLICS_LIMITE`, 120 par minute par défaut). Elle renvoie `{ouvertures, visites_site}`. Chaque clic compte, sans dédoublonnage par personne (même règle que le catalogue public). L'ajout de 1 se fait en base par la fonction `incrementer_clic_produit_public` (migration `2026_11_29_produits_publics_clics.sql`, appelable par le rôle de service seulement), pour que deux clics au même instant ne s'écrasent pas. Les deux totaux sont aussi dans le produit renvoyé (`ouvertures`, `visites_site`). Un produit retiré ou inconnu répond 404. Code : `compter_clic` dans `core/produits_publics.py`, tests `TestClics`.

## Vie de la communauté (30/11/2026)

Les étoiles, les commentaires et les partages passent par les routes communes du catalogue avec `type_element = "produit"`. Seul un produit publié les accepte ; un produit retiré ou inconnu répond 404.

- **Étoiles.** `POST /api/etoiles-catalogue-public/basculer`. Une par personne. `mon_etoile` est renvoyé avec le produit à une personne connectée.
- **Commentaires.** `GET`, `POST` et `DELETE` sur `/api/commentaires-catalogue-public`. Un compte suffit (aucun réglage de profil public exigé, contrairement aux autres éléments du catalogue). 1000 caractères au maximum (`PRODUITS_PUBLICS_COMMENTAIRE_MAX`). Les commentaires de produits portent `likes_count`, `dislikes_count` et `ma_reaction`. Seul l'auteur supprime son commentaire.
- **Réactions.** `POST /api/commentaires-catalogue-public/{id}/reaction` avec `{"valeur": 1 | -1 | 0}`, compte exigé, 60 par minute (`PRODUITS_PUBLICS_REACTIONS_LIMITE`). Table `reactions_commentaires_catalogue_public`, une ligne par personne et par commentaire.
- **Partages.** `POST /api/compteurs-catalogue-public/partages`, sans compte, chaque clic compte.
- **Compteurs.** `etoiles_count`, `commentaires_count`, `partages_count` sur le produit, `likes_count` et `dislikes_count` sur le commentaire. Des déclencheurs de la base les tiennent à jour, suppression de compte comprise ; le code ne les recompte jamais. Supprimer un produit supprime ses étoiles et ses commentaires.
- **Tris.** `GET /api/produits-publics?tri=` `recent` (défaut), `etoiles`, `visites` ou `commentaires` ; le plus récent départage les égalités.
- **Signaler un commentaire.** `POST /api/signalements`, type `commentaire_produit`, champ `commentaire_id` ; le serveur rattache lui-même le produit. Le traiter avec `retire` supprime le commentaire, jamais le produit ; le signalement reste avec son motif.
- **Code.** `core/communaute_produits.py`, tests `tests/test_produits_publics_communaute.py`.

## Carte du code

- `core/produits_publics.py` : validation et toute la logique.
- `core/images_produits_publics.py` : envoi, capture, purge d'un dossier.
- `core/config_produits_publics.py` : toutes les limites.
- `api/produits_publics.py` : routes. `api/signalements.py` : nouveau type de signalement.
- `migrations/2026_11_28_produits_publics.sql` : table `produits_publics` et colonne `produit_public_id` des signalements. `migrations/2026_11_29_produits_publics_pays.sql` : colonne `pays`.
- `migrations/2026_11_30_produits_publics_communaute.sql` : compteurs, type `produit`, table des réactions, `commentaire_id` des signalements, déclencheurs.
- Tests : `tests/test_produits_publics.py`, `tests/test_produits_publics_communaute.py`.

## Suppression du compte et export

`produits_publics` est purgée avec le compte (`core/purge_compte.py`, qui efface aussi le dossier d'images dans R2) et exportée (`produits_publics` dans `api/profiles.py`). La clé étrangère est en cascade vers `auth.users`. Les étoiles, commentaires et réactions du compte sont eux aussi purgés et exportés.

## État

Table et colonne `pays` appliquées sur la base de staging et sur la base de production (29/11/2026).

Migration `2026_11_30_produits_publics_communaute.sql` : appliquée sur la base de staging et sur la base de production (30/11/2026, la production avant que ce code arrive dans `main`). Vérifié ensuite sur la production : colonnes, déclencheurs, table des réactions (RLS activé, backend seul), fonction de partage, et les compteurs d'étoiles des produits correspondent aux lignes.
