# Génération Excel et LaTeX

[English version](./GENERATION_EXCEL_LATEX.md) · [Français](./GENERATION_EXCEL_LATEX.fr.md)

## Excel (`generer_document_excel`)

`core/generation_excel_riche.py` construit le classeur : plusieurs feuilles, formules vivantes, formats de nombres et de dates, largeurs de colonnes, en-têtes colorés choisis par le modèle, lignes de totaux, cellules d'hypothèses et graphiques.

`core/recalcul_excel.py` recalcule ensuite une copie avec LibreOffice. Les formules en erreur sont signalées au modèle, avec les valeurs calculées. Le fichier livré est celui d'openpyxl. Sans LibreOffice, le fichier est livré avec la mention « non vérifié ».

Les formules qui pourraient lire un fichier du serveur ou appeler une adresse (`WEBSERVICE`, références externes, `file:`, DDE) sont écrites comme du texte.

## LaTeX (`generer_document_latex`)

`core/compilation_latex.py` compile le `.tex` avec `pdflatex` avant la livraison. S'il échoue, rien n'est livré et les erreurs sont renvoyées au modèle (sauf avec `accepter_erreurs`). Le PDF compilé sert d'aperçu.

Le source est non sûr : `openin_any=p` et `openout_any=p` bloquent tout accès aux fichiers hors du dossier temporaire et de l'installation TeX, les commandes système sont coupées, l'environnement ne contient aucun secret du serveur, la durée et la mémoire sont limitées.

## Durées maximales

Les durées maximales des outils internes se changent avec des variables d'environnement, sans toucher au code. Sans variable, la valeur par défaut s'applique. Une valeur qui n'est pas un entier positif est ignorée.

| Variable | Ce qu'elle limite | Défaut |
|---|---|---|
| `CLASSINUS_LATEX_DUREE_MAX_SECONDES` | Compilation LaTeX (`pdflatex`, aussi la limite de temps de calcul du processus) | 45 s |
| `CLASSINUS_EXCEL_RECALCUL_DUREE_MAX_SECONDES` | Recalcul d'un classeur Excel par LibreOffice | 45 s |
| `CLASSINUS_OFFICE_DUREE_MAX_SECONDES` | Conversion d'un document Office par LibreOffice (la limite de temps de calcul est le double) | 60 s |
| `CLASSINUS_EXECUTION_CODE_DELAI_APPEL_SECONDES` | Délai de transport de l'appel MCP vers l'exécution de code et le navigateur | 300 s |

Les tailles maximales (5 Mo pour le recalcul Excel, 25 Mo pour la conversion Office) ne sont pas des réglages : elles sont écrites dans le message d'erreur montré à la personne. Elles sont définies dans `core/recalcul_excel.py` et `core/conversion_office.py`. Les valeurs vivent dans `core/plafonds_reglables.py`. Tests : `tests/test_delais_outils_internes.py`.

## Ce qu'il faut sur le serveur

Le `Dockerfile` installe les paquets TeX Live et `libreoffice-calc`. `railpack.json` (Railway) n'installe pas TeX : là, le `.tex` est livré avec la mention « non vérifié ».

## Tests

`python -m unittest test_generation_excel_riche test_compilation_latex`
