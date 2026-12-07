> [English version](./FEATURES_STATUS.md) · **Version française**

# Inventaire de disponibilité des fonctionnalités

**État du code source au 6 décembre 2026.** Ce document décrit les interrupteurs présents dans le code et l'enregistrement des routes. Ce n'est pas un rapport d'état de la production. Les réglages des déploiements réels, les identifiants des fournisseurs, les soldes des comptes externes, l'état de la base et les requêtes complètes réussies n'ont pas été vérifiés.

## Signification des statuts

- **Masquée par défaut :** l'interrupteur serveur est réglé sur `true`.
- **Disponible sous condition :** le réglage pédagogique personnel peut rouvrir l'interrupteur.
- **Exécution réelle non vérifiée :** le code et l'enregistrement des routes existent, mais le comportement en production n'a pas été testé.

## Interrupteurs côté serveur

Source de référence : `core/fonctions_desactivees.py`.

| Clé | Interrupteur par défaut | Rouverte par le mode pédagogique personnel ? |
|---|---|---|
| `bureau` | Masqué | Oui |
| `codes` | Masqué | Oui |
| `modes_conversation` | Masqué | Oui |
| `concentration` | Masqué | Non |
| `telephone` | Masqué | Non |
| `accessibilite` | Masqué | Non |
| `rappels` | Masqué | Non |

La liste serveur `FONCTIONS_REVELABLES` contient uniquement `bureau`, `codes` et `modes_conversation`. Le réglage personnel est lu dans `profiles.mode_pedagogique_actif`. Le backend ne considère donc pas une fonctionnalité masquée comme globalement disponible simplement parce que ses routes ou ses modules sont encore présents dans le dépôt. Le serveur MCP public partagé fonctionne différemment : `retirer_du_serveur_mcp` retire les outils concernés au démarrage lorsque l'interrupteur global est masqué ; le mode pédagogique d'un utilisateur ne réactive pas les outils de ce serveur MCP public partagé.

Le planificateur des rappels dans `api/main.py` ne démarre que lorsque `est_desactivee("rappels")` renvoie faux. Les routes des dossiers du téléphone sont enregistrées derrière l'interrupteur `telephone`. Les routes du Bureau, des codes de partage et des modes de conversation sont également enregistrées avec leurs interrupteurs respectifs.

Le frontend possède ses propres interrupteurs correspondants dans `lib/sectionsMasquees.ts`. `pourquoi_classinus` est propre au frontend et ne possède pas de clé backend.

## Nommage Programme : deux systèmes différents

L'ancienne implémentation Programme est isolée dans `_desactive_programme/`. Son fichier d'avertissement identifie l'ancien système classe/matière/chapitre et interdit sa réutilisation.

Un système distinct de notions liées à un code reste présent dans le code actif :
- `api/programme_notions.py` et `core/programme_notions.py` utilisent l'ensemble de données `notions` et rattachent les notions à un `code_id`.
- `api/programme_catalogue_public.py` et `core/programme_catalogue_public.py` publient des copies figées de ces notions liées à un code.
- `api/main.py` enregistre `programme_notions_router` et `programme_catalogue_public_router` derrière `_coupe("bureau")`.

Les modules métier précisent explicitement que ce système est distinct de l'ancien Programme. Ces routes sont masquées par défaut avec l'interrupteur du Bureau ; le mode pédagogique personnel peut rouvrir cet interrupteur. La similitude des noms ne signifie pas que les anciens fichiers isolés sont importés.

## Disponibilité de l'exécution de code et du navigateur

Le fournisseur d'exécution est sélectionné par `EXECUTION_CODE_FOURNISSEUR` dans `core/boites_isolees.py` :

- Lorsque la variable est absente ou invalide, le fournisseur par défaut est `e2b`.
- `EXECUTION_CODE_FOURNISSEUR=docker` sélectionne les boîtes Docker et nécessite `BOITES_URL` et `BOITES_TOKEN`.
- L'outil navigateur n'est disponible qu'en mode Docker et lorsque le service de boîtes est configuré et joignable.

La présence de `boites_service/`, de son README ou de ses fichiers Docker ne prouve pas que le service est actuellement déployé. Cette inspection du dépôt n'a pas vérifié le service Vultr/Coolify en direct, ses identifiants, ses quotas ni sa joignabilité réseau.

## Intégration Higgsfield

- `api/main.py` importe et enregistre `higgsfield_router`.
- `api/higgsfield.py` contient les routes de génération et de suivi Higgsfield, dont une vérification `/disponible`.
- Le client fournisseur vérifie la présence d'identifiants API configurés. L'enregistrement d'une route ne prouve pas que les identifiants, le quota ou l'accès fournisseur sont disponibles en production.
- Le chemin d'annulation Marketing Studio évite explicitement de prétendre annuler une génération côté fournisseur lorsqu'aucune opération d'annulation prise en charge n'est connue.

Le frontend contrôle quels effets exposent une action directe Générer. Voir `docs/status/FEATURES_STATUS.fr.md` dans le dépôt `classinus-frontend`. La présence de routes backend ne prouve pas que chaque aperçu du catalogue peut être généré depuis l'interface du produit.

## Limites de vérification

Cet inventaire vérifie uniquement les fichiers source. Il ne vérifie pas les variables des environnements de production, les endpoints réels, les migrations Supabase, les crédits fournisseur, la réussite d'une génération, les notifications ou le comportement des applications installées. Ne pas présenter ces éléments comme confirmés sans preuve distincte.
