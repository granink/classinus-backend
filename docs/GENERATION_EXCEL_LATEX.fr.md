# Génération Excel et LaTeX

[English version](./GENERATION_EXCEL_LATEX.md) · [Français](./GENERATION_EXCEL_LATEX.fr.md)

## Excel (`generer_document_excel`)

`core/generation_excel_riche.py` construit le classeur : plusieurs feuilles, formules vivantes, formats de nombres et de dates, largeurs de colonnes, en-têtes colorés choisis par le modèle, lignes de totaux, cellules d'hypothèses et graphiques.

`core/recalcul_excel.py` recalcule ensuite une copie avec LibreOffice. Les formules en erreur sont signalées au modèle, avec les valeurs calculées. Le fichier livré est celui d'openpyxl. Sans LibreOffice, le fichier est livré avec la mention « non vérifié ».

Les formules qui pourraient lire un fichier du serveur ou appeler une adresse (`WEBSERVICE`, références externes, `file:`, DDE) sont écrites comme du texte.

## LaTeX (`generer_document_latex`)

`core/compilation_latex.py` compile le `.tex` avec `pdflatex` avant la livraison. S'il échoue, rien n'est livré et les erreurs sont renvoyées au modèle (sauf avec `accepter_erreurs`). Le PDF compilé sert d'aperçu.

Le source est non sûr : `openin_any=p` et `openout_any=p` bloquent tout accès aux fichiers hors du dossier temporaire et de l'installation TeX, les commandes système sont coupées, l'environnement ne contient aucun secret du serveur, la durée et la mémoire sont limitées.

## Ce qu'il faut sur le serveur

Le `Dockerfile` installe les paquets TeX Live et `libreoffice-calc`. `railpack.json` (Railway) n'installe pas TeX : là, le `.tex` est livré avec la mention « non vérifié ».

## Tests

`python -m unittest test_generation_excel_riche test_compilation_latex`
