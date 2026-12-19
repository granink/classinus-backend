> [English version](./SKILL.md) · **Version française**

---
name: "Documents Excel"
description: "Méthode officielle Classinus pour créer ou modifier un classeur Excel (.xlsx) : plusieurs feuilles, formules vivantes, formats de nombres et de dates, mise en forme, graphiques. À lire avant de produire un fichier .xlsx."
---

# Classeurs Excel (.xlsx)

À utiliser quand l'utilisateur veut un classeur Excel, à créer ou à modifier. Pour un petit tableau à lire dans la réponse, ne fabrique pas de fichier.

## 1. Créer un nouveau classeur : utilise generer_document_excel

C'est la voie normale pour créer un classeur. Aucun bac à sable ni installation n'est nécessaire. Choisis des couleurs et une police qui vont avec le contenu, aucun thème n'est imposé. L'outil gère plusieurs feuilles, des formules vivantes (en anglais avec des virgules ; les noms français comme SOMME sont convertis), des formats de colonnes (`montant`, `pourcentage`, `date`...), une ligne de totaux, des cellules d'hypothèses, des largeurs de colonnes automatiques, des en-têtes figés avec filtres, des graphiques (colonnes, barres, ligne, camembert, nuage de points, aires) aux couleurs du classeur, des noms définis pour des formules lisibles (`=B2*TauxTVA`), des commentaires de cellule, une protection de feuille sans mot de passe, et une impression ajustée à la largeur d'une page. Les chiffres sont de vrais nombres et les dates de vraies dates, jamais du texte. Les formules sont recalculées avant la livraison : quand la réponse signale une formule en erreur, corrige-la et rappelle l'outil avant de donner le fichier. Au delà de 300 lignes environ, appelle-le d'abord avec le titre, les couleurs, les formats, les graphiques et les premières lignes (`suite_a_venir=true`), puis rappelle avec `suite_du_classeur` égal à l'URL renvoyée et seulement les nouvelles lignes, autant de fois que nécessaire, et mets `suite_a_venir=false` uniquement au dernier appel. Si une ligne « Attention » suit l'URL, une valeur a été corrigée ou refusée : vérifie-la ou signale-le.

Les données qu'une règle ou un calcul produit (des milliers de lignes fictives, une série, une table calculée) ne se tapent jamais ligne par ligne : écris un petit programme Python dans le bac à sable (sections suivantes) qui génère les lignes et écrit les totaux en vraies formules, avec `Workbook(write_only=True)` au-delà de quelques dizaines de milliers de lignes. Taper des centaines de lignes dans des appels d'outil est lent, coûteux et sujet aux erreurs.

Utilise le bac à sable (les sections suivantes) pour ce que l'outil ne sait pas faire, et pour les données générées : modifier un classeur existant, la mise en forme conditionnelle, les listes déroulantes, les cellules fusionnées, ou une mise en page qu'il ne propose pas.

## 2. Préparer le bac à sable (pour ce que l'outil ne sait pas faire)

Travaille avec l'outil gerer_execution_code.

1. Vérifie la bibliothèque : `python -c "import openpyxl; print(openpyxl.__version__)"`.
2. Si elle manque : `pip install openpyxl`. Si l'installation échoue faute de réseau, appelle l'action network, puis demander_acces_reseau pour pypi.org si besoin. Si pip refuse à cause d'un environnement géré, crée un environnement virtuel : `python -m venv /home/user/venv` puis `/home/user/venv/bin/pip install openpyxl`.
3. Si rien ne marche, dis-le et propose generer_document_excel pour ce qu'il sait faire (plusieurs feuilles, formules, formats, graphiques).

Limites : une commande dure 3 minutes au plus, run_command accepte 10000 caractères, un fichier ou un script ne dépasse pas 1 Mo. Pour beaucoup de lignes, écris les données dans un fichier (write_file) et garde un script court qui les lit.

## 3. Construire le classeur

- Une feuille par sujet, avec un nom clair de 31 caractères au plus, sans les caractères interdits `\ / ? * [ ] :`, tous différents.
- Les chiffres sont de vrais nombres et les dates de vraies dates, jamais du texte. Un calcul se fait avec une formule : écris la formule dans la cellule, par exemple `ws["D10"] = "=SUM(D2:D9)"`, au lieu d'y mettre le résultat calculé en Python. Ainsi le classeur reste vivant quand l'utilisateur change une valeur.
- Les formules sont écrites en anglais (SUM, IF, VLOOKUP, SUMIF) avec la virgule comme séparateur, quelle que soit la langue de l'utilisateur. Excel les traduit à l'ouverture.
- Formats : `cell.number_format = "#,##0.00"` pour les montants, `"0.0%"` pour les pourcentages, `"DD/MM/YYYY"` pour les dates.
- En-têtes en gras avec un fond de couleur, ligne figée (`ws.freeze_panes = "A2"`), filtres (`ws.auto_filter.ref = ws.dimensions`), largeur de colonne adaptée au contenu le plus long (avec un minimum et un maximum).
- Les valeurs de départ (taux, hypothèses) vont dans des cellules dédiées, étiquetées, et les formules y renvoient. Jamais un nombre magique répété dans dix formules.
- Graphiques avec `openpyxl.chart` (BarChart, LineChart, PieChart, ScatterChart, AreaChart) et `Reference` sur les cellules, avec un titre et des titres d'axes.
- Mise en forme conditionnelle et listes déroulantes (`DataValidation`) seulement quand elles servent.
- Très gros volume (plusieurs dizaines de milliers de lignes) : `Workbook(write_only=True)`.

## 4. Modifier un classeur existant

Choisis la méthode la plus simple qui convient :

- Pour un changement simple (définir une cellule ou une formule, ajouter une ligne ou une colonne, supprimer une ligne, ajouter ou renommer une feuille), appelle `modifier_document_conversation` avec le lien réel `url_fichier`. Aucun bac à sable n'est nécessaire et l'original reste intact. Lis d'abord le fichier avec `lire_document_conversation` pour connaître son contenu exact.
- Pour tout ce qui demande un contrôle fin (formats de nombre, mise en forme des cellules, largeurs de colonnes, graphiques, mise en forme conditionnelle), suis les étapes du bac à sable ci-dessous.

1. Copie le fichier joint dans le bac à sable avec importer_fichier (url_fichier : le lien réel indiqué après le fichier, jamais inventé).
2. Ouvre-le avec `load_workbook(chemin)` pour le modifier. Pour seulement lire les valeurs calculées, utilise `load_workbook(chemin, data_only=True)` et n'enregistre JAMAIS ce classeur : il aurait perdu toutes ses formules.
3. Enregistre sous un nouveau nom. L'original reste intact.

## 5. Vérifier avant de livrer

openpyxl n'évalue pas les formules et il n'y a pas de tableur dans ce bac à sable : tu ne peux pas voir les résultats. Vérifie donc par la structure : rouvre le fichier, liste les feuilles, les dimensions, et contrôle que chaque formule pointe vers des plages qui existent et qui sont bien remplies. Évite les erreurs classiques : division par zéro non protégée (`=IF(B2=0,0,A2/B2)`), plage décalée, référence à une feuille renommée. Dis honnêtement à l'utilisateur que les valeurs se calculent à l'ouverture dans Excel.

Si le classeur contient des graphiques ou des images, regarde le résultat avec `gerer_execution_code`, `action: "voir_image"`, `url_fichier` égal au lien du classeur (ou `path`), `page` pour la page imprimée : vérifie qu'un graphique ou une image est entier, lisible et pas caché derrière des cellules, et corrige avant de livrer.

## 6. Livrer

Utilise l'action download_files avec path vers ce seul fichier. Si le fichier dépasse la limite de taille de téléchargement, dis-le. Termine par une phrase : les feuilles, ce que contient chacune et les hypothèses que tu as posées.
