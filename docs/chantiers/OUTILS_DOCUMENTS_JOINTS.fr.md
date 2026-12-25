# Travail sur les documents joints (modifier un fichier, travailler sur des PDF)

[English version](OUTILS_DOCUMENTS_JOINTS.md) · **Version française**

Ajouté le 21 novembre 2026 à la demande de Bourama. Quand un utilisateur joint un document au chat, Classinus peut maintenant le modifier et rendre un nouveau fichier, au lieu de seulement le lire ou d'en créer un tout neuf. L'original n'est jamais modifié : chaque outil produit un NOUVEAU fichier, rangé dans la bibliothèque de l'utilisateur avec l'origine « Généré par l'IA ».

## Les outils

Cinq outils sur le serveur MCP `generation` (chat seulement). Ils ne sont PAS sur le serveur MCP public (`core/serveur_mcp_espace.py`) : les y ajouter demande l'accord explicite de Bourama.

| Outil | Ce qu'il fait |
| --- | --- |
| `modifier_document_conversation` | Modifie un fichier Word (.docx), Excel (.xlsx) ou PowerPoint (.pptx) joint, avec une liste d'opérations. |
| `fusionner_pdf` | Fusionne de 2 à 20 PDF joints, dans l'ordre donné. |
| `decouper_pdf` | Coupe un PDF par plages de pages (`["1-3", "4-6"]`) ou toutes les N pages. 20 fichiers au plus par appel. |
| `tourner_pages_pdf` | Tourne une partie ou toutes les pages de 90, 180 ou 270 degrés. |
| `remplir_formulaire_pdf` | Deux temps : appelé sans valeurs, il liste les champs du formulaire (aucun fichier créé) ; appelé avec des valeurs, il les remplit. |

Lire les tableaux d'un PDF n'est pas un nouvel outil : c'est un nouveau mode, `tableaux`, de l'outil existant `lire_document_conversation`. Il rend des tableaux Markdown, seulement pour les pages à texte natif (un scan n'a pas de tableau reconnaissable).

Les numéros de page, de diapositive, de ligne et de feuille commencent à 1, comme à l'écran.

## Opérations de `modifier_document_conversation`

Le modèle envoie une liste ; elles s'appliquent dans l'ordre sur une copie en mémoire. Si une seule échoue, **rien n'est livré** et le message nomme l'opération en cause : un fichier n'est jamais modifié à moitié.

- **Word** : `remplacer_texte` (corps, tableaux, en-têtes et pieds de page, mise en forme gardée), `ajouter_paragraphe`, `ajouter_titre`, `supprimer_paragraphe`, `ajouter_tableau`, `mettre_en_forme`, `inserer_image`, `inserer_graphique` (modifiable dans Word), `colorer_tableau`.
- **Excel** : `definir_cellule` (une valeur qui commence par `=` reste une formule), `ajouter_ligne`, `ajouter_colonne`, `supprimer_ligne`, `ajouter_feuille`, `renommer_feuille`, `mettre_en_forme`, `largeur_colonne`, `inserer_image`, `inserer_graphique`. Les formules et références suivent les lignes supprimées et les feuilles renommées.
- **PowerPoint** : `remplacer_texte`, `ajouter_diapositive`, `supprimer_diapositive`, `modifier_notes`, `mettre_en_forme`, `fond_diapositive`, `inserer_image`, `inserer_graphique`.

## Quand utiliser l'outil, quand utiliser le bac à sable

Les skills de plateforme Word, Excel et PowerPoint (`skills_plateforme/documents-*`) avaient déjà une méthode pour modifier un fichier : le copier dans le bac à sable de code et le changer avec une bibliothèque. Les deux restent, et la section 3 de chaque skill dit maintenant laquelle choisir :

- **Ce que l'outil sait faire** (texte, cellules, mise en forme, couleurs, images, graphiques) : l'outil. Pas de bac à sable, pas de réseau, plus rapide.
- **Le reste** (thème, mise en page, mise en forme conditionnelle, déplacement d'éléments) : la méthode du bac à sable du skill.

Le skill PDF (`documents-pdf`) suit le même partage : les quatre outils PDF pour fusionner, couper, tourner et remplir un formulaire standard sur des PDF joints, et le bac à sable pour tout le reste (filigrane, mot de passe, reconnaissance de texte, mise en page précise). Les skills de lecture (`lecture-pdf`, `lecture-fichiers`) renvoient vers le nouveau mode `tableaux`.

**Secours (25 décembre 2026).** Pour modifier un document existant, Classinus ne le recrée pas, sauf si la personne demande de le refaire. Quand l'outil ne suffit pas, il modifie le même fichier dans le bac à sable. Les descriptions des outils le disent au modèle, `gerer_execution_code` est proposé avec `modifier_document_conversation` (`DEPENDANCES_OUTILS`), et un échec d'opération renvoie vers le bac à sable.

## Limites

- Les fichiers que l'utilisateur a joints à la conversation, et ceux que Classinus a générés pour lui (Word, Excel, PowerPoint, PDF, image, audio, vidéo), par le lien de la bibliothèque comme par le lien de génération (20/12/2026). Le périmètre reste strict sur le compte : un lien inventé, venant d'un autre compte, ou d'un fichier que la personne n'a pas reçu ne renvoie rien. La recherche est dans `retrouver_fichier` (`core/lecture_media_conversation.py`) et sert donc aussi à la lecture des documents, des archives zip, des audios et des vidéos. Chaque modification crée un nouveau fichier, l'original n'est jamais écrasé.
- Les anciens formats Office (.doc, .xls, .ppt) ne se modifient pas. Un PDF protégé par mot de passe ne s'ouvre pas.
- Seuls les formulaires PDF standard (AcroForm) sont remplis, pas les formulaires XFA ni les documents à plat.
- Taille maximale d'un fichier : 25 Mo, modifiable par la variable d'environnement `DOCUMENT_TRAVAIL_TAILLE_MAX_MO` (`core/limites_media.py`).
- Excel : depuis le 25 décembre 2026 le classeur n'est plus reconstruit. Seules les parties modifiées sont réécrites, donc zones de texte, boutons, mini graphiques et graphiques existants sont conservés. Les macros (.xlsm) ne sont pas prises en charge.

## Code

| Fichier | Rôle |
| --- | --- |
| `core/modification_fichiers_office.py` | Les opérations Word, Excel et PowerPoint : des octets en entrée, des octets en sortie. |
| `core/xlsx_paquet.py`, `core/xlsx_fidele.py`, `core/xlsx_references.py`, `core/xlsx_objets.py` | Excel modifié sur place, sans reconstruction. |
| `core/retouche_word.py`, `core/retouche_pptx.py`, `core/retouche_commun.py` | Mise en forme, images et graphiques. |
| `core/travail_pdf.py` | Fusion, découpage, rotation, champs de formulaire et tableaux, avec pypdf et pdfplumber. |
| `core/outils_travail_documents.py` | Les cinq outils MCP : retrouver le fichier joint, publier le résultat, l'enregistrer dans la bibliothèque. |
| `core/lecture_document_conversation.py` | Le nouveau mode de lecture `tableaux`. |
| `migrations/2026_11_21_outils_travail_documents.sql` | Déclare les cinq outils comme disponibles côté plateforme. |
| `tests/test_travail_documents.py`, `tests/test_outils_travail_documents.py` | Tests avec de vrais fichiers Word, Excel, PowerPoint et PDF. |

Branchement : libellé et icône dans `core/registre_outils.py` (`REGISTRE_AFFICHAGE_OUTILS`), libellés anglais dans `core/libelles_outils_anglais.py`, catégories `generation_documents` et `document_joint`, et `core/main.py` donne les outils au modèle dès qu'un document est joint.

## Mise en ligne

1. Déployer le code du backend.
2. Appliquer la migration, d'abord sur la base de staging, puis en production. Sans elle, les outils existent dans le code mais ne sont jamais proposés au modèle (la liste est gardée 24 heures en cache : redéployer ou recharger le catalogue d'outils).
3. Lancer la synchronisation des skills de plateforme (`python -m scripts.synchroniser_skills_plateforme simuler`, puis `appliquer`) pour que les skills mis à jour arrivent en base.

Aucune table ni colonne contenant des données d'utilisateur n'est ajoutée : rien ne change pour la suppression de compte ni pour l'export des données, les fichiers générés passant par la bibliothèque existante, déjà couverte.
