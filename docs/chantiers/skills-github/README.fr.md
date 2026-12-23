# Skills trouvés sur GitHub (backend)

[English version](README.md) · **Version française**

Chantier du 6 décembre 2026, demandé par Bourama : Classinus peut chercher les skills que les gens publient sur GitHub, ainsi que les skills publics de Classinus lui-même, les montrer dans la conversation, et laisser la personne ouvrir l'aperçu puis cliquer elle-même sur Ajouter.

## Les règles

- **Classinus ne cherche jamais seul.** Il cherche seulement quand la personne le demande, ou après qu'elle a accepté sa proposition (« Tu veux que je cherche un skill pour ça ? »). La règle est écrite dans la description de l'outil `gerer_comportement_public` et dans le bloc d'affichage `skills`.
- **Classinus n'ajoute jamais un skill.** L'outil de l'IA sait seulement chercher et lire (`chercher_github`, `explorer_github`, `consulter_github`). L'ajout est une route à part que seul le bouton Ajouter appelle, après l'aperçu. Un test vérifie que l'outil n'appelle jamais la fonction d'ajout.
- **Rien n'est exécuté.** Un skill est un dossier de fichiers texte. Seuls les fichiers texte sont copiés. Les fichiers qui ne sont pas du texte ou qui sont trop gros sont laissés de côté, et la réponse les liste.
- **Les scripts sont annoncés.** L'aperçu liste les fichiers qui ressemblent à des scripts (`.py`, `.sh`, `.js`, un dossier `scripts/`), pour que la personne décide en connaissance de cause.

## Routes

Toutes demandent un compte et sont limitées en débit (`core/limitation_debit.py`).

| Route | Ce qu'elle fait |
| --- | --- |
| `GET /api/skills-github?q=` | Skills de GitHub qui correspondent aux mots |
| `GET /api/skills-github/apercu?depot=&dossier=` | `SKILL.md`, liste des fichiers, scripts repérés |
| `POST /api/skills-github/ajouter` | Copie le skill dans les skills de la personne (création normale, mêmes limites que l'éditeur) |

`depot` s'écrit `proprietaire/nom` ; `dossier` est le dossier du skill dans le dépôt (vide quand `SKILL.md` est à la racine). Les deux sont vérifiés avant tout appel (`verifier_reference`).

## Comment fonctionne la recherche

GitHub refuse la recherche dans le code sans jeton. Avec le jeton en lecture seule `GITHUB_TOKEN_RECHERCHE` (variable d'environnement facultative, jamais le jeton qui sert à pousser), la recherche cherche les fichiers `SKILL.md`. Sans lui, elle cherche les dépôts, puis repère leurs `SKILL.md` dans l'arbre du dépôt. Les dépôts archivés et les `SKILL.md` illisibles sont écartés, 3 skills au plus par dépôt sont gardés, ceux qui ont une description passent d'abord, puis les plus étoilés. Les résultats sont gardés 10 minutes en mémoire pour ménager la limite de requêtes de GitHub. Réglages (`core/config_skills.py`) : `SKILLS_GITHUB_RECHERCHE_RESULTATS`, `SKILLS_GITHUB_DELAI_SECONDES`, `SKILLS_GITHUB_CACHE_SECONDES`.

## Plan du code

- `core/skills_github.py` : toute la logique.
- `api/skills_github.py` : routes, enregistrées dans `api/main.py`.
- `core/outils_comportements_publics.py` : actions `chercher_github`, `explorer_github` et `consulter_github` de l'outil de l'IA. `explorer_github` et `consulter_github` acceptent un dépôt trouvé ailleurs (recherche web, lien donné par la personne, y compris une adresse `github.com/.../tree/branche/dossier`) : le dossier du skill est retrouvé par l'API GitHub (`lire_reference` et `explorer_depot` dans `core/skills_github.py`), jamais en clonant le dépôt. Les prompts et la description de l'outil de l'espace de travail code (`core/construction_system_prompt.py`, `core/profils_agents.py`, `core/outils_execution_code.py`) le disent explicitement, juste à côté de la consigne de cloner les autres dépôts publics.
- `core/profils_agents.py` : le bloc `skills` dans `INSTRUCTIONS_FORMATS_AFFICHAGE` (noms de champs communs avec `lib/affichagesRiches.ts` du frontend).
- `core/erreurs.py` : `SKILLS_GITHUB_INDISPONIBLE`, `SKILLS_GITHUB_LIMITE`, `SKILL_GITHUB_INTROUVABLE`, `SKILL_GITHUB_REFERENCE_INVALIDE`, `SKILL_GITHUB_ILLISIBLE` (français et anglais).
- Tests : `tests/test_skills_github.py`, `tests/test_affichages_riches_prompt.py`.

## Suppression du compte et export

Aucune nouvelle table, aucune nouvelle colonne. Un skill ajouté depuis GitHub devient une ligne normale de `skills` avec ses fichiers, déjà couverte par `core/purge_compte.py` et par l'export.

## Statut

Écrit et testé en local sur la branche `feat/skills-github`. Pas encore essayé sur un vrai serveur. Pour avoir la recherche dans le code, ajouter `GITHUB_TOKEN_RECHERCHE` (un jeton en lecture seule) sur le serveur (Coolify). La migration `migrations/2026_12_07_skills_origine_github.sql` ajoute la colonne qui évite les doublons : un second ajout du même skill rend la copie existante.
