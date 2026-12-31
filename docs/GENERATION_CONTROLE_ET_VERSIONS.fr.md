# Contrôle visuel et plusieurs versions des documents

[English version](GENERATION_CONTROLE_ET_VERSIONS.md) · **Version française**

Deux améliorations des outils `generer_document_word`, `generer_document` (PDF) et `generer_document_powerpoint`, ajoutées le 18 décembre 2026. Elles ne changent rien côté interface : tout se passe sur le serveur, et la personne voit seulement de meilleurs fichiers et, parfois, plusieurs choix.

## Contrôle visuel

Après la fabrication d'un fichier, le serveur mesure le rendu réel des pages et ajoute des lignes `Attention : Le contrôle visuel du rendu signale ...` à la réponse de l'outil. Le modèle corrige son contenu et rappelle l'outil (une seule fois, voir la description de l'outil).

Un second regard est fait par le modèle que la personne a choisi dans Classinus, jamais par un autre modèle choisi par le serveur : la réponse d'un fichier Word, PDF ou PowerPoint terminé demande à ce modèle de regarder lui-même les pages rendues (action `voir_image` de `gerer_execution_code`) et de corriger tout défaut net avant de dire que le fichier est prêt.

Pour un classeur Excel, l'image que `voir_image` montre au modèle est rendue depuis une copie dont chaque feuille est ajustée à la largeur d'une page, pour qu'il voie toutes les colonnes (`core/apercu_classeur.py`). Le fichier de la personne ne change pas. Au delà de 25 colonnes, la feuille garde sa pagination.

Le rendu vient d'un PDF :

- PDF : celui que WeasyPrint vient de produire, sans conversion.
- Word, PowerPoint et Excel : une conversion locale en PDF avec LibreOffice (`core/pagination_word.py`, fonction `pdf_du_fichier`). Une seule conversion à la fois, durée et mémoire limitées. Pour Word, la même conversion sert au contrôle, au comptage des pages (`pages_demandees`) et au maximum de pages des versions.

Ce PDF est mesuré avec pypdfium2 (`core/controle_visuel.py`), sans appeler de modèle : rapide, gratuit et identique d'un essai à l'autre.

| Défaut cherché | Word et PDF | PowerPoint | Excel (pages imprimées) |
|---|---|---|---|
| Mots imprimés les uns sur les autres (31 décembre 2026) | oui | oui | non |
| Texte qui sort de son bloc coloré (31 décembre 2026) | oui | oui | non |
| Texte ou image qui touche ou dépasse le bord | oui (tableau trop large, ligne qui ne se coupe pas) | texte seulement | oui (graphique trop grand, colonne très large) |
| Page vide (un numéro de page seul compte comme vide) | oui | oui | oui |
| Dernière page presque vide (20 mots ou moins) | oui, si le document a au moins 2 pages | non | non |
| Cellule qui affiche `###` (colonne trop étroite pour un nombre ou une date) | non | non | oui |

Règles :

- Le contrôle ne fait jamais échouer une génération. Conversion impossible, PDF illisible ou LibreOffice absent : aucun avertissement et le fichier est livré comme avant.
- Il ne tourne que sur le fichier final : pas sur les parties intermédiaires d'un document écrit en plusieurs appels (`suite_a_venir`), ni d'une présentation avec `partie_intermediaire=true`.
- Excel (ajouté le 19 décembre 2026) est contrôlé par `generer_document_excel` sur le fichier final seulement (pas sur une partie écrite avec `suite_a_venir`), après le recalcul des formules de `core/recalcul_excel.py`, qui reste un contrôle à part. La conversion utilise la mise en page d'impression de chaque feuille (ajustée à la largeur d'une page).
- Les documents de `generer_document_long` ne sont pas contrôlés.

## Plusieurs versions au choix

Le paramètre `autres_versions` (liste de styles) demande des versions supplémentaires du même contenu. Chaque style choisit des couleurs et des polices (Word et PDF : `couleurs`, `police`, `police_titres` ; PowerPoint : `couleurs`, `decor`, `police_titre`, `police_corps`). Le modèle choisit lui-même les styles, aucun thème n'est imposé. Le serveur fabrique chaque version sans que le modèle réécrive le texte.

Depuis le 26 décembre 2026, les versions sont systématiques : pour un nouveau document Word, PDF ou PowerPoint, le modèle doit proposer les styles (avec leurs couleurs), et ce qui manque est complété par le serveur, sans refuser l'appel. Pour un document écrit en plusieurs appels, seul le début est décliné, la personne choisit, puis la suite part du lien choisi. Une présentation faite sur le modèle de la personne n'a qu'une version. Les liens d'un lot se terminent par `#version-N-lot-X`, ce qui affiche le bouton de choix sur le site. Quand le document est complet, le lien finit par `-fini` : aucun bouton, et les couleurs d'une présentation sont proposées directement.

Le schéma d'outil envoyé au modèle marque `autres_versions` comme obligatoire et décrit chaque style : le modèle les donne dès le premier appel au lieu de l'apprendre par un refus. Seule exception, les modèles Groq, qui rejettent tout l'appel quand un champ requis manque.

Garde-fous, parce que chaque version coûte du temps de fabrication :

- Un maximum de versions, de pages et de diapositives (tableau ci-dessous). Au delà du maximum, seule la première version est faite et la réponse le dit.
- Si le nombre de pages n'a pas pu être compté, aucune autre version n'est faite.
- Jamais pour un document écrit en plusieurs appels, ni pour une présentation avec `url_presentation` : le style du début est gardé pour la suite.
- Les versions supplémentaires n'ont pas d'aperçu PDF d'envoi (le quota du service de conversion externe est gardé pour le fichier principal). Le lecteur de l'application ouvre le fichier directement.
- Le modèle ne doit l'utiliser que pour les documents où voir plusieurs apparences aide la personne (CV, lettre de motivation, plaquette, invitation, présentation). Cette consigne est dans la description des outils et dans les skills.

Dans la bibliothèque, les fichiers s'appellent `Titre (v1)`, `Titre (v2)`, `Titre (v3)` (noms sans mot de langue). Sans versions, le nom reste `Titre`.

## Réglages (variables d'environnement)

| Variable | Rôle | Défaut |
|---|---|---|
| `DOCUMENTS_CONTROLE_VISUEL` | `0` coupe le contrôle visuel | actif |
| `DOCUMENTS_CONTROLE_PAGES_MAX` | au delà, pas de contrôle (pages ou diapositives) ; plus haut que les 300 pages du mode long document, pour que tout document soit contrôlé en entier | 400 |
| `DOCUMENTS_VERSIONS_MAX` | nombre de versions, la première comprise | 3 |
| `DOCUMENTS_VERSIONS_PAGES_MAX` | pages au plus pour proposer plusieurs versions (Word, PDF) | 8 |
| `DOCUMENTS_VERSIONS_DIAPOS_MAX` | diapositives au plus pour plusieurs versions (PowerPoint) | 15 |

Les valeurs sont lues à chaque appel, et la description donnée au modèle les reprend au démarrage du serveur. Les seuils de mesure (distance au bord, mots d'une dernière page presque vide) sont dans `PARAMETRES` de `core/controle_visuel.py`.

## Modèles de documents

La compétence `documents-modeles` (`skills_plateforme/documents-modeles/`) donne la structure des documents les plus demandés : CV, lettre de motivation, lettre administrative, rapport de stage, examen avec corrigé, fiche de cours, business plan, devis et facture, compte rendu, dossier de candidature, présentation de projet, invitation. Elle est publiée au démarrage du serveur comme les autres compétences de plateforme.

## Tests

`test_controle_visuel.py` (mesures sur des PDF fabriqués, et sur un vrai Word si LibreOffice est installé ; les mesures d'Excel sont dans `test_generation_excel_avance.py`, qui utilise aussi un vrai rendu quand c'est possible) et `test_versions_documents.py` (maximums, refus, documents en plusieurs appels, noms dans la bibliothèque, outils MCP).

## Voir une présentation en plusieurs couleurs

Ajouté le 27 décembre 2026. Une fois la version choisie, le lecteur propose des pastilles de couleurs.

- Pour chaque nouvelle présentation, le modèle donne 3 palettes adaptées au sujet (`autres_couleurs`). Aucun fichier n'est fabriqué à ce moment.
- Le contenu des diapositives est gardé à côté du fichier (`documents/<identifiant>.contenu.json`) et supprimé avec lui.
- `GET /api/documents/couleurs?url=` donne les palettes, `POST /api/documents/couleurs` (`url`, `rang`) fabrique le fichier au toucher, puis le réutilise.
- D'autres palettes s'ajoutent en rappelant l'outil avec `url_presentation`, `diapositives` vide et `autres_couleurs`. L'outil redonne alors le lien, marqué `#couleurs-lot-X` : sa carte réapparaît dans la réponse avec les nouvelles pastilles.
- Longue présentation : le lien finit par `-suite` et la suite attend le bouton « Continuer ».
- Pas de couleurs pour une présentation faite sur le modèle de la personne, ni pour les présentations créées avant cet ajout.
- Une longue présentation complétée ou une présentation modifiée après coup garde ses palettes : son lien se termine par `#couleurs-lot-X` et le lecteur propose les couleurs.

Code : `core/couleurs_presentation.py`, `api/couleurs_presentation.py`. Test : `test_couleurs_presentation.py`.

## Documents faits par exécution de code, et écriture de droite à gauche

Un Word, PowerPoint, Excel ou PDF sorti du workspace de code (fichier seul ou archive ZIP) passe par les mêmes contrôles de pages et de formules que les outils de génération (`core/controle_fichier_code.py`).

Les paragraphes en arabe ou en hébreu produits par les outils de génération sont mis de droite à gauche dans Word, PowerPoint et PDF, et les tableaux sont inversés (`core/rtl_documents.py`). Les graphiques et les décorations des diapositives ne sont pas inversés.
