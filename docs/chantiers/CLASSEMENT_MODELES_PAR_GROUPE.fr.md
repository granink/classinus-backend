# Classement des modèles par groupe et abonnements

[English version](CLASSEMENT_MODELES_PAR_GROUPE.md) · **Version française**

Décidé par Bourama le 16 décembre 2026. Un modèle n'a plus de nom de palier : il se classe **seulement par son groupe**. Les abonnements sont **Free, Pro, Max et Ultra**, et rien d'autre ne porte ces noms.

## Pourquoi

Avant, chaque modèle portait trois étiquettes qui disaient la même chose : un palier (essentiel, pro, premium, max, ultra), un niveau (1 à 5) et un groupe (1 à 5). Les mots pro, max et ultra étaient aussi les noms des abonnements de la page Abonnements, donc « modèle Pro » ne voulait rien dire de sûr. Premium n'était même pas un abonnement.

## Les groupes de modèles

| Groupe | Nom affiché | Exemples |
| --- | --- | --- |
| 1 | Élite | Claude Fable 5.2, GPT-6.3 Astra, Gemini 4 Carbon, Muse Wonder |
| 2 | Puissant | Claude Opus 5.6, GPT-6.2 Sol, Gemini 4 Neon, Grok 4.7, DeepSeek V4 Pro, Mistral 5 Flash, Nemotron 3 Ultra |
| 3 | Avancé | Claude Sonnet 5.6, GPT-6.1 Terra, Grok 4.3, Muse Spark 1.3, Mistral 5 Nano, Gemini Helium, Nemotron 3.5 Super VL |
| 4 | Standard | Claude Haiku 5.5, GPT-6 Luna, Gemini 4 Hydrogen, DeepSeek V4.1 Flash, GLM 5.3, Qwen 3.8 27B, Muse Spark Open, Grok Build 0.1, Mistral Large 4, Nemotron 3.5 Lightning |
| 5 | Basique | GLM 5.3 Flash, Qwen 3.8 Flash Next, Muse Glimmer 30B, Nemotron Nano Omni 30B, Free Models Router |

Les noms affichés vivent dans `textes_modeles_llm` (clés `puissance_groupe_<n>`). Un fournisseur n'a **qu'un seul modèle par groupe** : la base l'impose (`modeles_llm_distributeur_groupe_key`). C'est le panneau de filtres (« Filtrer par puissance ») qui utilise ces groupes.

Note (20 décembre 2026) : Gemini 4 Argon est retiré (Google ne le propose plus, masqué avec `actif = false`). Mistral 5 Flash, Mistral 5 Nano et Mistral Large 4 sont servis uniquement par OpenRouter (`openrouter_seul`) ; leurs niveaux d'effort viennent du catalogue OpenRouter, avec une liste prudente de repli dans `core/efforts_modeles.py`. Leurs capacités (`voit_images`, `appelle_outils`, ...) restent à `NULL` tant que `scripts/verifier_capacites_modele.py` n'a pas été lancé là où les clés API existent.

## Les abonnements

Table `abonnements` : `cle`, `ordre`, `groupe_max`, `actif`. `groupe_max` est le groupe le plus puissant que l'abonnement ouvre ; il ouvre aussi tous les groupes plus légers (un groupe plus léger a un numéro plus grand).

| Abonnement | Ouvre les groupes |
| --- | --- |
| Free | 5 |
| Pro | 2, 3, 4, 5 |
| Max | 1, 2, 3, 4, 5 |
| Ultra | 1, 2, 3, 4, 5 |

En plus du groupe 5, le compte Free utilise les modèles débloqués pour tout le monde (table `deblocages_modeles`). Au 26 décembre 2026, ce sont notamment DeepSeek V4.1 Flash, GLM 5.3 et Qwen 3.8 27B (groupe 4).

C'est ce que dit la page Abonnements : Élite à partir de Max, Puissant dès Pro. Une personne sans abonnement, un visiteur ou un abonnement inconnu ont le plus bas (Free). Le palier d'une personne est donc la clé d'un abonnement (`deblocages_paliers.palier`, voir [le déblocage de palier](DEBLOCAGE_PALIERS.fr.md)).

## Sans toucher au code

- **Ajouter un modèle** : une ligne dans `modeles_llm` avec son `groupe` (1 à 5), son fournisseur et son identifiant. Il ne faut plus de palier ni de niveau. Le fournisseur ne doit pas avoir déjà un modèle dans ce groupe.
- **Changer ce qu'un abonnement ouvre** : modifier `groupe_max` dans `abonnements`.
- **Ajouter un abonnement** : une ligne dans `abonnements`, son nom affiché dans `textes_modeles_llm` (clé `palier_nom_<cle>`, en français et en anglais).
- Le serveur relit la configuration environ toutes les minutes.

## Textes de la page Abonnements

Les noms de modèles se remplissent avec un repère `{modeles:groupe_<n>}` (par exemple `{modeles:groupe_1}` pour les modèles Élite), rempli par `core/liste_attente.py`. Un repère inconnu ou vide disparaît avec ses parenthèses, il ne s'affiche jamais brut.

## Ce qui a changé dans le code

- `core/fournisseurs_llm.py` : la configuration est rangée par groupe (`config["groupes"]`, du plus léger 5 au plus puissant 1) et lit la table `abonnements` (`config["abonnements"]`). Les réponses de l'API n'envoient plus le champ `palier` d'un modèle : elles envoient `groupe`.
- `core/deblocage_paliers.py` : un palier est un abonnement. Les anciens noms (essentiel, premium, specialise) sont refusés, et une ancienne ligne qui les porte ne donne rien.
- `core/liste_attente.py` : repères par groupe.
- Le palier `specialise` (accès anticipé) a disparu : l'accès anticipé passe seulement par `acces_anticipe_modeles`.
- Frontend : le type d'un modèle n'a plus de `palier`.

## Migrations, dans cet ordre

1. `migrations/2026_12_16_abonnements_et_groupes.sql` : ajoute la table `abonnements`, l'unicité par fournisseur et groupe, et le nom Free. Sans danger pour l'ancien serveur.
2. `migrations/2026_12_16_textes_reperes_par_groupe.sql` : passe les repères des textes aux groupes. **Après** le déploiement du nouveau serveur.
3. `migrations/2026_12_16_retrait_palier_niveau_modeles.sql` : retire les colonnes `palier` et `niveau` de `modeles_llm`. Quand les étapes 1 et 2 sont vérifiées.
4. `migrations/2026_12_17_textes_mots_du_panneau.sql` : la page Abonnements nomme les groupes avec les mots du panneau (Élite, Puissant, Avancé, Standard, Basique).

La base Staging n'est pas touchée par ces migrations : les lancer aussi sur elle quand `main` y est fusionné.

## Tests

`tests/test_deblocage_paliers.py`, `tests/test_modeles_reserve_abonnement.py`, `tests/test_config_modeles_lectures.py`, `tests/test_liste_attente.py` et les autres tests de modèles couvrent les groupes, les abonnements, la lecture de la table `abonnements` (et son repli si elle manque) et les anciens noms refusés.
