# Connexion requise dans le chat

[English version](CONNEXION_REQUISE.md) · [Français]

Deux cas où Classinus doit dire clairement qu'une connexion est nécessaire, au lieu de répondre comme si de rien n'était.

## 1. La session n'existe plus

Exemple : la personne se déconnecte depuis un autre appareil. Le navigateur envoie encore son ancien jeton.

- `api/auth.py` : `utilisateur_optionnel` renvoie toujours `None`, mais note sur la requête quand Supabase a explicitement refusé le jeton (statuts 400, 401, 403, ou session absente). La dépendance `session_refusee_par_supabase` donne cette information à une route. Aucun appel de plus à Supabase.
- `api/chat.py` : quand le jeton a été refusé, la route répond par le message fixe `SESSION_EXPIREE` (français ou anglais selon `Accept-Language`) sans jamais appeler le modèle.
- Un vrai visiteur (aucun jeton) et une panne de Supabase (erreur réseau, 429, 5xx) ne reçoivent jamais ce message : le chat continue comme avant.

## 2. Un visiteur demande un outil réservé aux comptes

Pour un visiteur, les serveurs réservés aux comptes (connecteurs, exécution de code) sont retirés du catalogue.

- `core/routage_outils.py` : `note_outils_reserves_aux_comptes` construit une note, avec la liste des serveurs réservés prise dans le registre (`necessite_utilisateur`) et la phrase `CONNEXION_REQUISE_POUR_OUTIL` dans les deux langues.
- `core/boucle_agent.py` : quand `demander_outils` ne trouve rien (ou que le catalogue est vide) et que `compte_connecte` est faux, la note est ajoutée à la réponse donnée au modèle. Le paramètre vaut vrai par défaut : les chemins de reprise et les autres appelants ne changent pas.
- `core/main.py` : transmet `compte_connecte=bool(user_id)` sur les chemins principaux du chat.

Limites : la note n'apparaît que si le modèle cherche un outil et ne trouve rien. C'est le modèle qui dit la phrase, on lui demande de la reprendre mot pour mot, ce n'est pas garanti.

Tests : `tests/test_session_refusee.py`, `tests/test_connexion_requise_outils.py`.
