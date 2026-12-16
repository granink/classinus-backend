# Ce qui est configuré dans Supabase et pas dans ce code

[English version](SUPABASE_CONFIGURATION.md) · **Version française**

**Instantané de la base de production : 7 décembre 2026.** À lire avant de conclure qu'une chose n'existe pas, ou qu'elle fonctionne d'une certaine façon, à partir du seul code source.

Ce n'est pas un inventaire de la base. Le document ne liste que les endroits où lire le code, sans lire la base réelle, mène à une mauvaise conclusion. Les chiffres ci-dessous sont un instantané daté : ils changent sans aucun commit dans ce dépôt.

## 1. Quels modèles existent et qui peut les choisir

Le sélecteur de modèle se construit à l'exécution à partir de tables, pas d'une liste dans le code.

- Tables : `modeles_llm`, `fournisseurs_llm`, `abonnements` (Free, Pro, Max, Ultra et le groupe le plus puissant que chacun ouvre), `textes_modeles_llm` (textes du sélecteur, en français et en anglais), `acces_anticipe_modeles`, `deblocages_modeles`. Un modèle se classe par son groupe (1 Élite à 5 Basique), voir [le classement des modèles par groupe](./chantiers/CLASSEMENT_MODELES_PAR_GROUPE.fr.md).
- Capacités de chaque modèle (depuis le 14 décembre 2026) : colonnes `voit_images`, `voit_videos`, `entend_audio`, `appelle_outils` et `capacites_verifiees_le` de `modeles_llm`, remplies depuis `scripts/verifier_capacites_modele.py` avant l'ajout d'un modèle. `NULL` veut dire pas vérifié. Voir [Capacités des modèles](./CAPACITES_MODELES.fr.md).
- Instantané : 27 modèles de 9 fournisseurs (Anthropic, OpenAI, Google, xAI, Meta, DeepSeek, Z.ai, Alibaba, NVIDIA). Cinq fournisseurs (Anthropic, OpenAI, Google, xAI, Meta) portent le drapeau `reserve_abonnement` au niveau du fournisseur, et deux modèles le portent individuellement (renommé depuis `bientot` le 7 décembre 2026, car l'ancien nom laissait croire à « bientôt » alors que le drapeau veut dire « réservé aux abonnés »). Une personne sans accès voit ces modèles grisés avec un verrou, et un clic ouvre la page des abonnements (`/abonnements`). Aucun texte montré aux personnes ne vit dans le code : l'info-bulle du verrou (clé `reserve_abonnement`), le badge (clés `badge_groupe_<n>`) et les noms des niveaux d'effort de réflexion (clés `effort_<niveau>`) sont des lignes de `textes_modeles_llm`, en français et en anglais, donc ils se changent dans Supabase seul. Si une ligne manque, le texte est simplement vide. Le mot sur une section du menu (par exemple Articles) est une autre chose et veut bien dire une page qui n'existe pas encore.
- Qu'une personne puisse choisir un modèle donné dépend de plusieurs éléments ensemble : le drapeau du fournisseur, une liste d'accès anticipé, des déblocages manuels, l'abonnement de la personne, et une clé présente sur le serveur. Le code applique ces règles (`core/fournisseurs_llm.py`), mais le résultat pour une personne donnée ne se déduit pas du code seul.
- `DISTRIBUTEURS_RESERVE_ABONNEMENT` dans le code n'est qu'une valeur de repli, utilisée quand la base ne répond pas. Ce n'est pas l'état réel.
- La base ne garde que le nom de la variable d'environnement qui contient la clé d'un fournisseur, jamais la clé. Les clés sont des variables d'environnement du serveur et ne sont pas dans ce dépôt.
- Les migrations de `migrations/` sont l'historique des changements, pas le catalogue actuel.

## 2. Quels outils sont réellement proposés

- Table : `registre_outils_plateforme`.
- Un outil n'est proposé que si sa ligne est marquée disponible. `core/mcp_tools.py` croise ce que le code sait faire avec cette table.
- Instantané : 133 outils enregistrés, tous marqués disponibles. Un outil qui existe dans le code mais n'a pas de ligne disponible n'est pas proposé.

## 3. Limites de l'exécution de code

- Table : `execution_code_configuration` (une seule ligne).
- Elle contient les minutes par jour et par mois, les délais des commandes et des téléchargements, les limites de taille des sorties et des fichiers, le budget mensuel, le modèle de bac à sable et les domaines autorisés.
- Les valeurs réelles sont dans cette ligne. Ne déduisez pas une limite d'une constante trouvée dans le code.

## 4. Règles d'accès dans la base

- Instantané du schéma public : 40 politiques de sécurité par ligne, 39 fonctions SQL, 9 déclencheurs, 1 vue, et les extensions `vector`, `pg_net` et `supabase_vault`.
- Seuls 15 des 200 fichiers de migration mentionnent la sécurité par ligne, et 22 définissent des fonctions. Un fichier de migration est une instruction, pas la preuve de ce qui a été appliqué.
- Ne concluez pas que le contrôle d'accès est présent ou absent à partir de ce dépôt. Il faut le vérifier sur le schéma réel.
- Aucune fonction Edge de Supabase n'est déployée. La logique serveur est le backend Python de ce dépôt.

## 5. Contenu visible qui est une donnée, pas du code

Certains textes et pages que voit une personne sont des lignes, pas des fichiers : les articles de blog (`articles_blog`), les textes légaux (`contenu_legal`), les textes du sélecteur cités plus haut, la bibliothèque publique et le catalogue public de notions. Un texte introuvable dans le code peut se trouver là.

## 6. Skills

- Les skills officiels de la plateforme sont dans `skills_plateforme/` et sont synchronisés dans la base par `scripts/synchroniser_skills_plateforme.py`. Le dossier de ce dépôt en est la source.
- Les skills créés par des personnes appartiennent à leur compte, n'existent que dans la base et ne font pas partie de ce dépôt.

## Comment utiliser ce document

Dire ce que dit le code, dire que cette partie dépend de la base réelle, et dire clairement quand vous n'avez pas pu le vérifier. Les statuts et les règles de preuve sont dans le [guide d'audit IA](AI_AUDIT_GUIDE.fr.md).
