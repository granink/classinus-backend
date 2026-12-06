> [English version](./VULTR_AGENT_RUSH.md) · **Version française**

# Classinus × Vultr : Blast Radius Zero

> **Note historique de hackathon, pas garantie sur le produit ou le déploiement actuel.** Ce document conserve une description technique préparée pour Vultr Agent Rush. La configuration actuelle du serveur, les identifiants fournisseur, les règles réseau et les services en cours d'exécution doivent être vérifiés séparément avant de s'y fier. Les URL de démonstration, de vidéo et de présentation ne sont pas enregistrées dans ce dépôt.

## Contexte

Description technique de Classinus pour la piste **Blast Radius Zero** du hackathon Vultr Agent Rush (lablab.ai). Dans ce scénario, l'agent peut exécuter du code et piloter un navigateur Web. Ces actions se déroulent dans des conteneurs Docker isolés et temporaires sur un serveur Vultr, afin qu'une erreur de l'agent ou d'une page consultée reste confinée.

- URL de démonstration : non enregistrée dans ce dépôt.
- Vidéo de démonstration : non enregistrée dans ce dépôt.
- Présentation PDF : non enregistrée dans ce dépôt.

## Services Vultr décrits dans le dossier de hackathon

| Service Vultr | Rôle décrit |
|---|---|
| **Cloud Compute** à Francfort | Serveur de contrôle. Une machine exécute Coolify, le backend Classinus et le service qui crée et détruit les environnements isolés. |
| **Serverless Inference** (API compatible OpenAI) | Appels aux modèles de l'agent. Le document de candidature cite GLM 5.3 et GLM 5.3 Flash, Qwen 3.8 27B et Qwen 3.8 Flash Next, Nemotron Nano Omni 30B et Muse Glimmer 30B. DeepSeek passe également par Vultr avec une route de secours. |
| **Groupe Firewall** | Applique des restrictions d'accès au port du service de sandbox sur le serveur. |

Le document de candidature indique que le frontend reste sur Vercel et que l'authentification et les données restent sur Supabase. Ces indications sont historiques et ne remplacent pas une vérification du déploiement réel.

## Architecture décrite

```mermaid
flowchart LR
    U[Personne utilisant Classinus] --> F[Frontend sur Vercel]
    F --> B[Backend Classinus sur le serveur Vultr]
    B -->|Appels LLM| V[Vultr Serverless Inference]
    B -->|HTTP + jeton| S[Service de boîtes]
    S -->|une boîte par conversation| C[Boîte de code]
    S -->|une boîte par conversation| N[Boîte navigateur : Chromium + Playwright]
    C -->|seule sortie| P[Proxy à liste d'autorisation]
    N -->|seule sortie| P
    P -->|domaines autorisés, ports 80 et 443| I[Internet]
```

Seul le service de boîtes accède au socket Docker. Le backend communique avec ce service en HTTP avec un jeton.

## Protections décrites pour chaque boîte

| Protection | Mécanisme décrit |
|---|---|
| Processus isolé | Un conteneur Docker par conversation, utilisateur non privilégié (UID 1000), capacités Linux supprimées, `no-new-privileges`, système de fichiers en lecture seule. |
| Mémoire, processeur et processus | Limites `--memory`, absence de swap, `--cpus` et `--pids-limit` configurables. |
| Disque | Volume temporaire `tmpfs` plafonné. |
| Durée | Les commandes directes sont arrêtées après 60 secondes (code de sortie 124). |
| Absence de secrets dans la boîte | La boîte reçoit uniquement les variables du proxy, jamais une clé Classinus ou Vultr. |
| Réseau fermé par défaut | Réseau Docker interne, sans accès direct à Internet. |
| Sortie contrôlée | Le proxy autorise les domaines un par un, sur les ports 80 et 443, uniquement vers des adresses publiques. Les réseaux internes et les adresses link-local sont refusés. |
| Destruction | La suppression d'une boîte efface son conteneur et son volume. La mise en pause arrête le conteneur mais conserve les fichiers. |

Les détails de déploiement du service de boîtes sont documentés dans `boites_service/README.md`.

## Approbation humaine et liste d'autorisation

La boîte navigateur peut ouvrir des pages, cliquer, saisir du texte et prendre des captures d'écran. Un modèle de vision examine les captures. Toute action finale (envoyer, payer, supprimer, publier ou confirmer) passe par l'action `submit` et demande une approbation à la personne à chaque fois. Il n'existe pas d'option « toujours autoriser ». L'ouverture d'un nouveau site demande également l'accord de la personne pour autoriser le domaine.

Le contenu affiché par une page Web est traité comme une donnée non fiable, jamais comme une instruction.

## Scénario de démonstration décrit

Depuis une boîte de code, l'agent tente d'accéder à un site absent de la liste d'autorisation et à l'adresse de métadonnées internes du serveur. Le document de candidature rapporte que le proxy refuse les deux requêtes avec une erreur HTTP 403.

Les essais décrits dans le dossier comprennent :
- l'appel à l'outil d'exécution de code et le retour du véritable résultat avec l'utilisateur non privilégié ;
- la lecture d'une valeur UUID imprévisible depuis une capture du navigateur ;
- l'attente d'une approbation avant l'envoi final d'un formulaire ;
- l'arrêt d'un programme qui dépasse la limite de temps ;
- le refus des sites non autorisés et des adresses internes.

Ces résultats sont ceux rapportés dans le document de candidature ; ils ne constituent pas un nouveau test effectué lors du nettoyage du dépôt.

## Limites connues dans la note d'origine

- Les fichiers d'une boîte résident en mémoire (`tmpfs`) : un redémarrage du serveur efface les espaces de travail.
- Chromium fonctionne sans son propre sandbox, car la boîte ne dispose pas de capacités Linux. L'isolation repose sur le conteneur.
- Les tâches démarrées en arrière-plan avec `run_background` ne sont pas arrêtées par la limite de 60 secondes. Une boîte inactive est mise en pause après une période d'inactivité, cinq minutes par défaut, et ses fichiers sont conservés.

## Configuration mentionnée

Les variables backend mentionnées dans le dossier sont :

```env
EXECUTION_CODE_FOURNISSEUR=docker
BOITES_URL=https://<adresse du service de boîtes>
BOITES_TOKEN=<jeton aléatoire partagé avec le service>
VULTR_INFERENCE_API_KEY=<clé Vultr Serverless Inference>
```

Sans `EXECUTION_CODE_FOURNISSEUR=docker`, le backend conserve l'ancien fournisseur de sandbox. Le déploiement du service de boîtes sur Coolify est décrit dans `boites_service/README.md`.

Tests hors ligne mentionnés : `python3 -m unittest test_boites_isolees test_boites_service`.

Le frontend Classinus est dans [granink/classinus-frontend](https://github.com/granink/classinus-frontend).

## Portée de ce document

Ce texte archive une description de hackathon. Il ne certifie ni l'état actuel du serveur Vultr, ni la disponibilité de Serverless Inference, ni l'état des clés, crédits, règles réseau, services Coolify, ni le résultat d'un test de sécurité effectué aujourd'hui. Pour l'architecture actuelle du backend, consulter `docs/ARCHITECTURE.fr.md` et `docs/DEPLOIEMENT.fr.md`, puis vérifier le service réellement déployé.
