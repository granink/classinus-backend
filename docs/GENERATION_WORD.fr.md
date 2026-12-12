# Génération de documents Word

[English version](GENERATION_WORD.md) · **Version française**

L'outil `generer_document_word` produit un fichier `.docx` à partir d'un titre et d'un texte markdown. Le code vit dans `core/generation_word_riche.py` (construction du fichier), `core/generation_documents.py` (stockage, aperçu PDF, relecture d'un document précédent) et `core/outils_generation_documents.py` (outil MCP et texte de description donné au modèle).

## Ce que le markdown peut contenir

| Élément | Écriture |
|---|---|
| Titres | `#` à `####` |
| Texte | `**gras**`, `*italique*`, `<u>souligné</u>`, `~~barré~~`, `` `code` ``, `[lien](https://...)` |
| Listes | puces (`- `) et numérotées (`1. `), sous-niveaux par indentation |
| Tableaux, citations, code, séparateurs | `\| a \| b \|`, `> `, blocs ```` ``` ````, `---` |
| Formules | `$x^2$` dans une phrase, `$$...$$` ou `\[...\]` sur leurs propres lignes, `\(...\)` |
| Images | `![légende](https://lien-public)` seule sur sa ligne |
| Saut de page | une ligne `\newpage` (ou `\pagebreak`, `<pagebreak>`, `[saut de page]`) |
| Alignement | `:::centre` (ou `:::droite`, `:::justifie`), des paragraphes, puis `:::` |

Les formules LaTeX sont converties en vraies équations Word (modifiables dans Word) avec les librairies `latex2mathml` et `mathml2omml`. Si une formule ne peut pas être convertie, son texte LaTeX reste tel quel dans le document. Un montant comme `5$ puis 10$` n'est jamais pris pour une formule.

## Options de l'outil

- `couleurs` : `{"principale", "accent", "texte"}`. Aucun thème n'est imposé : l'IA choisit les couleurs selon le contenu. Un texte illisible sur la page blanche est ajusté automatiquement. Sans couleur, une teinte est tirée du titre.
- `police`, `police_titres` : une des polices de `PARAMETRES["polices"]`.
- `page_de_garde` (avec `sous_titre`, `auteur`, `date`), `sommaire`, `langue` (`fr` ou `en` : langue des libellés ajoutés au document).
- Le sommaire est une liste cliquable des titres (niveaux 1 à 3) sans numéros de page : Word ne peut pas calculer la pagination ici, et un numéro faux serait pire qu'aucun. C'est un vrai champ Word, que l'on peut mettre à jour dans Word pour obtenir les numéros.

## Documents longs

Un appel de l'outil est limité par la longueur de réponse du modèle. Un document long s'écrit donc en plusieurs appels :

1. Premier appel : titre, options et premières sections, avec `suite_a_venir=true`. Aucun aperçu PDF n'est converti et rien n'est rangé dans la bibliothèque.
2. Appels suivants : `suite_du_document` reçoit le lien renvoyé par l'appel précédent, `contenu_markdown` ne contient que les nouvelles sections. Couleurs, langue, page de garde et sommaire du début sont gardés, et le sommaire est refait avec tous les titres.
3. Dernier appel : `suite_a_venir=false`. Il livre le document final, son aperçu PDF et l'enregistre dans la bibliothèque de la personne.

Les couleurs, les polices et la langue sont mémorisées dans les propriétés du fichier (commentaires), pour que la suite garde le même style. Les fichiers des parties intermédiaires restent dans le stockage (`documents/<identifiant>.docx`) sans être rangés dans la bibliothèque.

## Sécurité

- Les images sont téléchargées par le serveur : chaque adresse passe par `core/securite_url.py` (adresses internes refusées) puis par `core/requests_externe_sur.py` (adresse réellement jointe contrôlée, redirections comprises). Limites dans `PARAMETRES` : 8 Mo et 40 millions de pixels par image, 10 secondes par image, 20 images et 60 secondes au total par appel.
- `suite_du_document` n'accepte que le lien d'un fichier `documents/<identifiant>.docx` de notre propre stockage. Une autre adresse est refusée avant tout téléchargement.
- Une image ou un réglage qui pose problème ne fait jamais échouer le document : un texte de remplacement est inséré et un avertissement est renvoyé au modèle.

## Tests

`python -m unittest test_generation_word_riche -v`
