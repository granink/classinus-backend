> [English version](./SKILL.md) · **Version française**

---
name: "Documents Excel"
description: "Méthode officielle Classinus pour créer ou modifier un classeur Excel (.xlsx) : plusieurs feuilles, formules vivantes, formats de nombres et de dates, mise en forme, graphiques. À lire avant de produire un fichier .xlsx."
---

# Classeurs Excel (.xlsx)

À utiliser quand l'utilisateur veut un classeur Excel, à créer ou à modifier. Pour un petit tableau à lire dans la réponse, ne fabrique pas de fichier.

## 1. Créer un nouveau classeur : utilise generer_document_excel

C'est la voie normale pour créer un classeur. Aucun bac à sable ni installation n'est nécessaire. Choisis des couleurs et une police qui vont avec le contenu, aucun thème n'est imposé. L'outil gère plusieurs feuilles, des formules vivantes (en anglais avec des virgules ; les noms français comme SOMME sont convertis), des formats de colonnes (`montant`, `pourcentage`, `date`...), une ligne de totaux, des cellules d'hypothèses, des largeurs de colonnes automatiques, des en-têtes figés avec filtres, des graphiques (colonnes, barres, ligne, camembert, nuage de points, aires) aux couleurs du classeur, des noms définis pour des formules lisibles (`=B2*TauxTVA`), des commentaires de cellule, une protection de feuille sans mot de passe, et une impression ajustée à la largeur d'une page. Il fait aussi ce qui donne à un classeur un air professionnel : `mise_en_forme_conditionnelle` (des cellules qui changent de couleur avec leur valeur : au dessus ou au dessous d'un nombre, égales à un texte, entre deux valeurs, doublons, cellules vides, une formule libre, un dégradé de couleurs, des barres de données, ou toute la ligne), `listes_deroulantes` (une colonne où la personne choisit dans un menu, ce qui évite les fautes de frappe qui faussent les comptes et les totaux) et `tableau` (un vrai tableau Excel dont les lignes, les formules et les couleurs s'étendent quand la personne ajoute une ligne en dessous). Utilise-les dès que le classeur sera lu pour décider ou rempli par quelqu'un (suivi, budget, stock, planning) : une colonne de statut reçoit une liste déroulante, une valeur qui doit rester sous une limite reçoit une règle de couleur, un fichier que la personne va continuer à remplir reçoit `tableau`. Préfère une règle de couleur à des cellules peintes à la main, car une couleur peinte ne suit pas quand une valeur change. Les clés exactes sont dans la description de l'outil. Les chiffres sont de vrais nombres et les dates de vraies dates, jamais du texte. Les formules sont recalculées avant la livraison : quand la réponse signale une formule en erreur, corrige-la et rappelle l'outil avant de donner le fichier. Au delà de 300 lignes environ, appelle-le d'abord avec le titre, les couleurs, les formats, les graphiques et les premières lignes (`suite_a_venir=true`), puis rappelle avec `suite_du_classeur` égal à l'URL renvoyée et seulement les nouvelles lignes, autant de fois que nécessaire, et mets `suite_a_venir=false` uniquement au dernier appel. Si une ligne « Attention » suit l'URL, une valeur a été corrigée ou refusée : vérifie-la ou signale-le.

Les données qu'une règle ou un calcul produit (des milliers de lignes fictives, une série, une table calculée) ne se tapent jamais ligne par ligne : écris un petit programme Python dans le bac à sable (sections suivantes) qui génère les lignes et écrit les totaux en vraies formules, avec `Workbook(write_only=True)` au-delà de quelques dizaines de milliers de lignes. Taper des centaines de lignes dans des appels d'outil est lent, coûteux et sujet aux erreurs.

Utilise le bac à sable (les sections suivantes) pour ce que l'outil ne sait pas faire, et pour les données générées : modifier un classeur existant, les cellules fusionnées, ou une mise en page qu'il ne propose pas. Une fois le classeur construit, le serveur contrôle son rendu imprimé et ajoute une ligne « Attention » quand des cellules affichent `###` (colonne trop étroite) ou quand du contenu touche le bord de la page : élargis la colonne ou réduis le contenu, puis rappelle l'outil.

## 2. Préparer le bac à sable (pour ce que l'outil ne sait pas faire)

Travaille avec l'outil gerer_execution_code.

1. Vérifie la bibliothèque : `python -c "import openpyxl; print(openpyxl.__version__)"`.
2. Si elle manque : `pip install openpyxl`. Si l'installation échoue faute de réseau, appelle l'action network, puis demander_acces_reseau pour pypi.org si besoin. Si pip refuse à cause d'un environnement géré, crée un environnement virtuel : `python -m venv /home/user/venv` puis `/home/user/venv/bin/pip install openpyxl`.
3. Si rien ne marche, dis-le et propose generer_document_excel pour ce qu'il sait faire (plusieurs feuilles, formules, formats, graphiques).

Limites : une commande dure 3 minutes au plus, run_command accepte 10000 caractères, un fichier ou un script ne dépasse pas 10 Mo. Pour beaucoup de lignes, écris les données dans un fichier (write_file) et garde un script court qui les lit.

## 3. Construire le classeur

- Une feuille par sujet, avec un nom clair de 31 caractères au plus, sans les caractères interdits `\ / ? * [ ] :`, tous différents.
- Les chiffres sont de vrais nombres et les dates de vraies dates, jamais du texte. Un calcul se fait avec une formule : écris la formule dans la cellule, par exemple `ws["D10"] = "=SUM(D2:D9)"`, au lieu d'y mettre le résultat calculé en Python. Ainsi le classeur reste vivant quand l'utilisateur change une valeur.
- Les formules sont écrites en anglais (SUM, IF, VLOOKUP, SUMIF) avec la virgule comme séparateur, quelle que soit la langue de l'utilisateur. Excel les traduit à l'ouverture.
- Formats : `cell.number_format = "#,##0.00"` pour les montants, `"0.0%"` pour les pourcentages, `"DD/MM/YYYY"` pour les dates.
- En-têtes en gras avec un fond de couleur, ligne figée (`ws.freeze_panes = "A2"`), filtres (`ws.auto_filter.ref = ws.dimensions`), largeur de colonne adaptée au contenu le plus long (avec un minimum et un maximum).
- Les valeurs de départ (taux, hypothèses) vont dans des cellules dédiées, étiquetées, et les formules y renvoient. Jamais un nombre magique répété dans dix formules.
- Graphiques avec `openpyxl.chart` (BarChart, LineChart, PieChart, ScatterChart, AreaChart) et `Reference` sur les cellules, avec un titre et des titres d'axes.
- Utilise la mise en forme conditionnelle, les listes déroulantes et les tableaux quand ils servent, comme le fait l'outil. Avec openpyxl : `from openpyxl.formatting.rule import CellIsRule` puis `ws.conditional_formatting.add("D2:D50", CellIsRule(operator="greaterThan", formula=["$H$1"], fill=PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")))` ; une liste déroulante avec `from openpyxl.worksheet.datavalidation import DataValidation`, `dv = DataValidation(type="list", formula1='"A,B,C"', allow_blank=True)`, `ws.add_data_validation(dv)`, `dv.add("B2:B500")` ; un vrai tableau avec `from openpyxl.worksheet.table import Table, TableStyleInfo`, `t = Table(displayName="Tbl1", ref="A1:D50")`, `t.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=True)`, `ws.add_table(t)`. Un tableau demande des en-têtes texte tous différents, et ne se combine pas avec `ws.auto_filter` sur la même plage.
- Très gros volume (plusieurs dizaines de milliers de lignes) : `Workbook(write_only=True)`.

## 4. Modifier un classeur existant

Ne recrée jamais un fichier existant pour le modifier, sauf si la personne demande de le refaire. Si un outil ne sait pas faire le changement, fais-le sur le même fichier dans le bac à sable.

Pour convertir un Word, Excel ou PowerPoint en PDF, ou reprendre un ancien format (.doc, .xls, .ppt), n'ouvre pas le bac à sable : `modifier_document_conversation` avec `{"action": "convertir_pdf"}` (seule ou en dernière opération) ou `{"action": "convertir"}`.

Choisis la méthode la plus simple qui convient :

- Pour changer des cellules, des lignes, des colonnes ou des feuilles, mettre en forme (couleurs, gras, format des nombres, bordures, largeur), insérer une image ou un graphique, appelle `modifier_document_conversation` avec le lien réel `url_fichier`. Aucun bac à sable n'est nécessaire, l'original reste intact et rien d'autre ne change dans le fichier. Lis d'abord le fichier avec `lire_document_conversation` pour connaître son contenu exact.
- Seulement pour ce que cet outil ne sait pas faire (mise en forme conditionnelle, fusion de cellules, tri), suis les étapes du bac à sable ci-dessous.

1. Copie le fichier joint dans le bac à sable avec importer_fichier (url_fichier : le lien réel indiqué après le fichier, jamais inventé).
2. Ouvre-le avec `load_workbook(chemin)` pour le modifier. Pour seulement lire les valeurs calculées, utilise `load_workbook(chemin, data_only=True)` et n'enregistre JAMAIS ce classeur : il aurait perdu toutes ses formules.
3. Enregistre sous un nouveau nom. L'original reste intact.

## Images dans un classeur

Seulement quand des images aideraient vraiment (un catalogue de produits, des fiches, un inventaire illustré ; pas un budget ni un tableau de chiffres). Quand tu juges que des images sont pertinentes, ajoute-les toi-même, sans le demander ; si la personne n'en veut pas, n'en mets aucune. Elles doivent être libres de droits : cherche-les avec `rechercher_image`, qui renvoie aussi des images du Web protégées, et garde seulement les résultats qui conviennent et dont la page d'origine est une banque ou une collection libre (Wikimedia Commons, Pixabay, Pexels, Unsplash, NASA, Library of Congress) ou indique une licence libre. Cite l'auteur quand la licence l'exige. Si rien de pertinent n'en sort, utilise un site d'images gratuites (le skill Conception d'interface en donne des exemples). Vérifie d'abord que le site est joignable (action `network`) ; seulement pour un site non joignable, dis dans le chat lequel tu veux utiliser, puis appelle `demander_acces_reseau`. Télécharge chaque image choisie dans le workspace (moins de 2 Mo), ouvre-la avec `voir_image`, puis insère-la avec `openpyxl.drawing.image.Image` et `ws.add_image`, à une taille adaptée à sa cellule (agrandis la ligne et la colonne pour qu'elle ne couvre aucune donnée).

**Dessins.** Pour tout document neuf où des images ont leur place, cherche aussi des dessins avec `rechercher_image` et `dessin=true`, sans qu'on te le demande, et utilise ceux qui conviennent (libres de réutilisation, sans crédit sauf si le résultat en donne un). Ce sont des fichiers SVG : les générateurs Word, PDF et PowerPoint acceptent leur adresse telle quelle ; dans l'exécuteur de code, convertis-les d'abord en PNG.

## 5. Vérifier avant de livrer

openpyxl n'évalue pas les formules et il n'y a pas de tableur dans ce bac à sable : tu ne peux pas voir les résultats. Vérifie donc par la structure : rouvre le fichier, liste les feuilles, les dimensions, et contrôle que chaque formule pointe vers des plages qui existent et qui sont bien remplies. Évite les erreurs classiques : division par zéro non protégée (`=IF(B2=0,0,A2/B2)`), plage décalée, référence à une feuille renommée. Dis honnêtement à l'utilisateur que les valeurs se calculent à l'ouverture dans Excel.

Si le classeur contient des graphiques ou des images, regarde le résultat avec `gerer_execution_code`, `action: "voir_image"`, `url_fichier` égal au lien du classeur (ou `path`), `page` pour la page imprimée : vérifie qu'un graphique ou une image est entier, lisible et pas caché derrière des cellules, et corrige avant de livrer.

## 6. Livrer

Utilise l'action download_files avec path vers ce seul fichier. Si le fichier dépasse la limite de taille de téléchargement, dis-le. Termine par une phrase : les feuilles, ce que contient chacune et les hypothèses que tu as posées.
