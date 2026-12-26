# Déblocage de palier par personne

[English version](DEBLOCAGE_PALIERS.md) · **Version française**

Ajouté le 25 novembre 2026 à la demande de Bourama. Un administrateur peut débloquer le palier d'une personne, avec ou sans date de fin. Plus tard, le webhook d'un paiement appellera la même fonction : **aucun moyen de paiement n'est branché dans cette étape.**

## Règle : Classinus n'a qu'un seul agent

Classinus n'est pas une plateforme multi-agents. Il n'y a qu'**un seul agent**. Un palier, un abonnement ou un déblocage appartient à **la personne**, jamais à un agent. Cette règle est écrite à trois endroits pour que plus personne n'ait à la redemander : le commentaire de la table `agents` dans Supabase, `CLAUDE.md` (et `CLAUDE.fr.md`), et ce document.

## Table `deblocages_paliers`

Sécurité par ligne activée et aucune règle : seul le backend (clé secrète Supabase) lit et écrit. `ON DELETE CASCADE` vers `auth.users`, et la table figure dans `core/purge_compte.py` et dans l'export des données (`api/profiles.py`).

| Colonne | Rôle |
| --- | --- |
| `user_id` | La personne qui reçoit le palier. |
| `palier` | La clé d'un abonnement de la table `abonnements` (free, pro, max, ultra). Aucune contrainte en base : le code le valide, donc ajouter un abonnement ne demande aucune migration. |
| `source` | `manuel` aujourd'hui, `paiement` quand le webhook existera. |
| `accorde_par`, `motif` | Qui l'a accordé et pourquoi (500 caractères au plus). |
| `debut`, `expire_le` | Début, et fin facultative. Sans `expire_le`, le déblocage dure jusqu'à sa révocation. |
| `revoque_le` | Rempli par une révocation. La ligne reste (historique). |

Un déblocage est **actif** quand `revoque_le` est vide et que `expire_le` est vide ou dans le futur. Le palier d'une personne est le **plus haut** de ses déblocages actifs, dans l'ordre de la table `abonnements` de Supabase. Les déblocages s'ajoutent : en accorder un nouveau n'en retire aucun.

## Routes (réservées aux comptes `profiles.role = 'admin'`)

Toutes demandent un jeton de connexion. Pour désigner la personne, donner soit `user_id`, soit `email` (un seul des deux).

| Route | Ce qu'elle fait |
| --- | --- |
| `GET /api/admin/deblocages-paliers?user_id=...` ou `?email=...` | Les déblocages actifs et le plus haut palier débloqué (`palier_debloque`). |
| `POST /api/admin/deblocages-paliers` | Corps : `user_id` ou `email`, `palier`, `expire_le` (facultatif, date ISO ; sans fuseau, lue en UTC), `motif` (facultatif). Accorde le palier. |
| `POST /api/admin/deblocages-paliers/revoquer` | Corps : `user_id` ou `email`. Révoque tous les déblocages actifs de la personne. |

Les erreurs passent par des codes stables `DEBLOCAGE_*` (`core/erreurs.py`) avec un message français et un message anglais.

## Débloquer depuis le tableau de bord Supabase

Sans passer par la route, insérer une ligne dans `deblocages_paliers` : `user_id`, `palier`, et si besoin `expire_le`. Mettre `source` à `manuel` (valeur par défaut). Pour révoquer, remplir `revoque_le`.

## Désigner un administrateur

Les routes demandent `profiles.role = 'admin'` pour le compte qui appelle. Aucun compte n'a ce rôle par défaut : le donner à la main dans la table `profiles`.

## Code

- `core/deblocage_paliers.py` : toute la logique (`debloquer`, `revoquer`, `deblocages_actifs`, `palier_debloque_de`, `etat`). Le futur webhook appellera `debloquer(..., source="paiement")`.
- `api/deblocage_paliers.py` : la couche HTTP.
- `core/fournisseurs_llm.py` : `ordre_des_paliers()` donne l'ordre des abonnements ; `modeles_reserve_abonnement_pour_agent(..., avec_verrous_palier=True)` ajoute les modèles verrouillés.
- `migrations/2026_11_25_deblocages_paliers.sql` : la table et le commentaire de la règle sur `agents`.
- `tests/test_deblocage_paliers.py` : tests sans accès au réseau.

## Accès aux modèles : le palier de la personne

Décidé par Bourama le 25 novembre 2026 : **tout le monde voit tous les modèles et tous les paliers**, ceux au-dessus de son abonnement sont **grisés avec le verrou** (comme les modèles « Bientôt », le badge Max reste comme aujourd'hui), et chacun n'accède qu'à ce que son palier permet.

- **Quel palier ?** C'est l'abonnement de la personne (free, pro, max ou ultra) : le plus haut déblocage actif de la personne (`core/deblocage_paliers.py`, `palier_pour_modeles`). Sans déblocage, un visiteur sans compte ou une personne sans abonnement a le **palier le plus bas**. Si la base ne répond pas, on retombe aussi sur le plus bas : on ne donne jamais plus que ce qu'on sait.
- **Ce que chaque abonnement ouvre.** Un modèle n'a plus de nom de palier : il porte seulement son groupe (1 Élite à 5 Basique). La colonne `abonnements.groupe_max` dit le groupe le plus puissant que l'abonnement ouvre, et il ouvre aussi tous les groupes plus légers. Aujourd'hui : Free ouvre le groupe 5, Pro les groupes 2 à 5, Max et Ultra tous les groupes. Voir [le classement des modèles par groupe](CLASSEMENT_MODELES_PAR_GROUPE.fr.md).
  Les modèles débloqués pour tout le monde (table `deblocages_modeles`) s'ajoutent à ce que Free ouvre.
- **La liste** (`GET /api/agents/{id}`, `api/agents.py`) : `modeles_disponibles` contient ce que le palier de la personne permet de choisir. `modeles_reserve_abonnement` contient (ancien nom `modeles_bientot`, toujours envoyé pour les applications installées avant le 7 décembre 2026) les modèles « Bientôt » **et** ceux d'un palier au-dessus du sien (même forme, donc le frontend les montre grisés avec le verrou sans changement ; un clic ouvre le même parcours qu'aujourd'hui). Fonction : `modeles_reserve_abonnement_pour_agent(..., avec_verrous_palier=True)` dans `core/fournisseurs_llm.py`.
- **La vérification** (`api/chat.py`, `_resoudre_modele_force`) : le modèle envoyé par le client est revalidé côté serveur avec le palier de la personne. Un modèle grisé ne peut jamais être imposé.
- **Le palier de l'agent** (`agents.palier_debloque`, qui contient maintenant la clé d'un abonnement, `ultra` aujourd'hui) ne décide plus de l'accès des personnes : il n'y a qu'un seul agent. `distributeur_debloque` reste lu (il dit quels fournisseurs sont ouverts). Les écrans de création et de modification de l'agent (réservés à son créateur) n'ont pas changé.
- **L'accès anticipé** n'est pas un palier : il passe seulement par la table `acces_anticipe_modeles`. L'ancien palier `specialise` n'existe plus (depuis le 16 décembre 2026, aucun modèle ne l'utilisait).

## Ce qui n'est PAS encore fait

- Les crédits mensuels des paliers ne sont pas gérés ici.
- Aucun webhook et aucun fournisseur de paiement.
- Aucun écran : l'administrateur passe par les routes ou par Supabase.

## Limites connues

- La recherche par e-mail parcourt les comptes page par page (jusqu'à 10 000 comptes). Au-delà, utiliser `user_id`.
- Une personne peut cumuler plusieurs déblocages actifs : pour raccourcir une date de fin, révoquer puis accorder à nouveau.
