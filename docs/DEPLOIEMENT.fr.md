> [English version](./DEPLOIEMENT.md) · **Version française**

# Déploiement du backend

## Important : la configuration du dépôt n'est pas l'état réel du déploiement

Ce dépôt contient plusieurs chemins de déploiement. Les fichiers Git indiquent comment construire et démarrer un service ; ils ne prouvent pas quel fournisseur, serveur, ensemble de variables ou commit sert actuellement la production.

Le README racine du dépôt décrit un déploiement Vultr/Coolify. Le dépôt conserve aussi une configuration compatible Railpack et une checklist de déploiement Railway. Aucun tableau de bord Railway ou Vultr n'a été consulté pour rédiger ce document. Ne pas affirmer que Railway ou Vultr est l'hôte actuel de production sans vérifier le tableau de bord du service réel et le commit déployé.

## Chemins de déploiement présents dans le dépôt

### Service FastAPI avec Railpack

- `Procfile` définit la commande de démarrage Uvicorn.
- `railpack.json` définit les paquets système d'un build Railpack.
- `requirements.txt` contient les principales dépendances Python.
- `api/main.py` est le point d'entrée FastAPI.
- `docs/deployment/RAILWAY_DEPLOY.fr.md` conserve un instantané de configuration Railway provenant d'un audit antérieur. Considérer ses variables et détails de service comme historiques jusqu'à vérification dans le tableau de bord Railway actuel.

Ces fichiers permettent un déploiement compatible Railpack. Leur présence ne prouve pas que la production fonctionne actuellement sur Railway.

### Docker et service de sandbox Vultr

Le dépôt contient également un chemin de déploiement Docker. Le service de sandbox facultatif se trouve dans `boites_service/` et possède des instructions de déploiement Coolify/Vultr.

Le backend choisit le fournisseur d'exécution de code avec `EXECUTION_CODE_FOURNISSEUR` :
- `e2b` est la valeur par défaut lorsque la variable est absente ou invalide.
- `docker` sélectionne les boîtes Docker et nécessite `BOITES_URL` et `BOITES_TOKEN`.

L'outil navigateur est disponible uniquement lorsque le mode Docker est configuré et que le service de boîtes est joignable. La présence de `boites_service/` ne prouve pas que le service est actuellement déployé ou connecté.

Le service de boîtes parle à Docker par un proxy filtrant (`socket-proxy` dans `boites_service/docker-compose.yml`), et son port écoute sur `127.0.0.1` sauf si `BOITES_ECOUTE` dit autre chose. Si le backend joint le service par l'adresse publique du serveur et son port, et non par le proxy inverse en HTTPS, définir `BOITES_ECOUTE=0.0.0.0` et protéger le port par un pare feu. Voir `DONNEES_ET_SECURITE.fr.md`.

### Clé de chiffrement des jetons stockés

Définir `JETONS_CLE_CHIFFREMENT` sur le backend (Railway, production et staging) pour activer le chiffrement des jetons OAuth stockés. Générer la clé avec `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` et en garder une copie dans un gestionnaire de mots de passe : sans elle, les jetons chiffrés sont illisibles et les personnes doivent reconnecter leurs comptes. Lancer ensuite une fois `python -m scripts.chiffrer_jetons_existants simuler` puis `appliquer` pour chiffrer les lignes déjà stockées. Utiliser une clé différente pour staging et pour la production.

### Service séparé de montage vidéo

Le dépôt contient `api/main_montage.py` et `Dockerfile.montage` pour un service de montage distinct. Le backend principal peut lui déléguer le montage lorsque `MONTAGE_VIDEO_URL` est configurée. Vérifier le service cible et la variable d'environnement avant de considérer ce chemin comme actif.

## Checklist avant déploiement

1. Vérifier le service cible réel, le fournisseur, la branche et le commit dans son tableau de bord.
2. Vérifier les variables d'environnement de ce service précis. Ne jamais copier de secrets dans Git ou dans la documentation.
3. Appliquer les migrations Supabase requises avant d'activer le code correspondant.
4. Vérifier les services externes et les URL de retour OAuth par rapport à l'URL publique réellement utilisée par le service.
5. Contrôler les logs de build, de démarrage et `/health`.
6. Tester les fonctionnalités sensibles sur l'environnement de destination.
7. Confirmer que les tâches de fond et les services facultatifs requis fonctionnent.

Un retour arrière du code ne restaure pas automatiquement la base de données. Vérifier séparément la compatibilité des migrations.

## Synchronisation des skills officiels

Les skills officiels de `skills_plateforme/` sont synchronisés vers la base et le stockage par le serveur en arrière-plan au démarrage (`core/synchro_skills_demarrage.py`). La variable `SKILLS_PLATEFORME_SYNCHRO=non` désactive cette synchronisation. Vérifier le processus déployé et ses journaux avant d'affirmer que la synchronisation fonctionne actuellement en production.
