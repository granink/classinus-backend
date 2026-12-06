# Mesures du 01/12/2026 (production, api.classinus.com)

Chronologie d'un message (heures du 22:32, journaux Coolify de classinus-prod) :
- La question part vers le modèle vers 22:32:15,9, après la lecture du catalogue Vultr (/v1/models). Environ 7 s de préparation depuis l'arrivée du message.
- Côté modèle : environ 2,2 s (Vultr glm-5.3, pas de succès du cache de consigne, 22 000 jetons en entrée).

Chaîne de préparation (ordre de grandeur, à confirmer avec les temps par étape) :
| Étape | Coût |
|---|---|
| Avant le début du chat : `_resoudre_modele_force`, lectures de `agents` et `palier_pour_modeles` | environ 0,5 s |
| Vagues de contexte de `chat()` (rattachement, comportements, persona, guide, mode source, sommaire mémoire, catalogue, connexions, puis notions pertinentes, comportements reçus, code actif) | environ 1,5 s |
| Découverte MCP (parallèle) | environ 0,9 s |
| `_construire_system_prompt` (47 598 caractères de base_notion) | environ 1,4 s |
| Dernières lectures avant l'appel du modèle | environ 1,4 s |

Géographie : serveur Vultr à Francfort, Supabase production et staging à `us-west-1`. Coût par lecture : environ 0,2 s. Nombre de lectures sur le chemin d'un message : une quarantaine.

Ce que je n'ai pas prouvé : les 5 lectures de configuration des modèles vues dans les journaux à 09:6 à 10:6 sont un rafraîchissement en arrière plan (d'après le code), je n'affirme pas qu'elles bloquent.
