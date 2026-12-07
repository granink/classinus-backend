# Correctifs de l'audit de sécurité du 7 décembre 2026

[English version](RESUME.md) · Français

- **Statut** : en cours. Le code est écrit sur la branche, la migration Supabase est appliquée. Reste : définir la clé de chiffrement sur Railway, chiffrer les lignes existantes, redéployer le service de boîtes, validation de Bourama, fusion.
- **Dernière mise à jour** : 2026-12-07
- **Dépôts concernés** : classinus-backend, classinus-frontend, Supabase (staging et production), serveur Vultr (service de boîtes)
- **Branche(s)** : `chantier/correctifs-audit-securite` dans classinus-backend et dans classinus-frontend

## Le but, en langage clair
Un audit du dépôt, lu comme le ferait quelqu'un qui ne connaît pas les raisons des choix, a relevé des architectures risquées. Bourama a demandé de corriger les six premières, sauf si le dépôt contient une raison qui les justifie.

## Ce qui est déjà fait
Vérifié dans le code et dans Supabase :
1. **Jetons OAuth en clair** : chiffrement Fernet de `access_token`, `refresh_token`, `client_secret`, `bearer_token` (`core/chiffrement_jetons.py`, branché dans les neuf modules de connexions). Tests dans `tests/test_chiffrement_jetons.py`. Script `scripts/chiffrer_jetons_existants.py` pour les lignes déjà stockées.
2. **Row Level Security** : en production elle était déjà active sur toutes les tables (vérifié en base le 7 décembre), l'audit se trompait sur l'état réel mais le dépôt ne le garantissait pas. Migration `2026_12_07_securite_rls_et_droits.sql` appliquée sur staging et production : RLS partout, droits `anon` et `authenticated` retirés des tables de jetons, déclencheur qui active la RLS sur toute nouvelle table. Garde dans `tests/test_migrations_rls.py`.
3. **Clé service unique** : non supprimée (le backend est la couche d'autorisation). Compensée par le point 2 et documentée dans `docs/DONNEES_ET_SECURITE.md`.
4. **Socket Docker** : le service de boîtes passe par `socket-proxy` (appels filtrés, socket en lecture seule), port écoutant sur `127.0.0.1` par défaut, `no-new-privileges` et `cap_drop ALL`.
5. et 6. Voir le dépôt classinus-frontend (en-têtes de sécurité, signature des mises à jour).

## Ce qui reste à faire
1. Définir `JETONS_CLE_CHIFFREMENT` sur Railway (production et staging, deux clés différentes), puis lancer `python -m scripts.chiffrer_jetons_existants simuler` puis `appliquer`. Tant que la clé n'est pas définie, les jetons restent en clair.
2. Redéployer `boites_service` sur le serveur Vultr avec le nouveau `docker-compose.yml`, puis lancer `verifier_serveur.sh`. Non essayé en vrai : aucun serveur Docker ici. Si le backend joint le service par l'adresse publique et le port, définir `BOITES_ECOUTE=0.0.0.0`.
3. Pour fermer complètement la porte Docker : Docker en mode rootless ou runtime isolé (sysbox, gVisor).
4. Valider avec Bourama, fusionner dans `main`, supprimer les branches et ce dossier.

## Décisions prises par le propriétaire
- 7 décembre : corriger les six premiers points de l'audit, dans une nouvelle branche, sauf justification trouvée dans le dépôt.

## Questions ouvertes et incertitudes
- Le chiffrement n'a pas tourné contre une vraie base avec de vraies connexions : à essayer sur staging après avoir défini la clé.
- La clé service unique (point 3) reste : la supprimer demande de réécrire l'accès aux données avec le jeton de chaque personne, un chantier à part.

## Instructions pour le prochain relecteur ou la prochaine IA
Vérifier d'abord dans le dépôt réel et dans Supabase l'état de chaque point avant de continuer. Ne jamais écrire la clé de chiffrement dans le dépôt ni dans la documentation.
