> [English version](./guide.md) · **Version française**

# Dessiner une présentation en HTML

Tu dessines la présentation toi-même. Classinus n'impose ni mise en page, ni couleurs, ni style. Ce guide donne les bonnes pratiques, ce qu'il faut éviter et les contraintes techniques.

## Avant de dessiner

1. **Le récit.** Une phrase par diapositive, qui dit la conclusion. Lues à la suite, ces phrases convainquent déjà.
2. **La direction visuelle.** Pour ce sujet, ce public et ce lieu : fond, couleurs, polices, grille. Elle doit sembler impossible à reprendre telle quelle pour un autre sujet. Écarte la première idée venue si elle irait à n'importe quel sujet.

## Bonnes pratiques

- Le titre d'une diapositive donne la conclusion, en une ou deux lignes.
- Une seule idée par diapositive. Le détail va dans les notes de l'orateur.
- La forme suit le contenu : une comparaison, une suite, une proportion, un chiffre ne se montrent pas de la même façon.
- La composition occupe la diapositive, avec des alignements nets et un vide voulu.
- La taille des titres et des chiffres tranche nettement avec le texte courant.
- Les compositions changent d'une diapositive à l'autre, la direction visuelle reste.
- La couverture, vue seule, dit le sujet et annonce une intention.

Exemple de jugement. Faible : « Résultats », puis six puces. Fort : « Les inscriptions ont été multipliées par sept en un an », et un graphique qui le montre.

## À éviter

- Trait de couleur sous les titres, barres décoratives sur les bords, rangées de cartes identiques par réflexe, petit libellé en capitales au-dessus de chaque titre.
- Emojis décoratifs, formules creuses, énumérations toujours par trois, tirets longs et doubles tirets.
- Fond crème ou bleu marine et or choisis par habitude.
- Diapositive « Merci » vide.
- Tout nom, chiffre, date ou citation inventé. Ce qui manque s'écrit « [à compléter] ».

## Contraintes techniques

- Réponds par un seul document HTML : un bloc `<style>`, puis une `<section class="slide">` par diapositive. Chaque diapositive fait 1280 x 720 pixels et rien n'en sort.
- Aucun script, aucune ressource extérieure (ni police, ni image, ni feuille de style en ligne).
- Polices : Calibri, Cambria, Arial ou Times New Roman.
- Texte de 18 px au moins, notes de sources 14 px au moins.
- Le texte est du vrai texte, dans des éléments HTML, jamais dans un dessin SVG.
- Pas de `::before`, `::after`, `filter` ni `transform` : ils deviennent des images ou se déplacent à la conversion.
- Laisse de la marge dans les blocs de texte : PowerPoint peut couper les lignes un peu autrement que le navigateur.
- Notes de l'orateur : attribut `data-pptx-notes="..."` sur la section.

## Tableaux et graphiques

- Un tableau s'écrit avec `<table>`.
- Un graphique est un bloc vide avec une largeur et une hauteur, jamais dessiné à la main :

```html
<div data-graphique='{"type":"colonnes","categories":["2025","2026"],"series":[{"nom":"Inscrits","valeurs":[120,900]}],"couleurs":["#C2410C"],"en_avant":1}' style="width:720px;height:400px;color:#1c1c1c;font-family:Calibri"></div>
```

`type` : `colonnes`, `barres`, `ligne` ou `anneau`. `couleurs` : la couleur d'accent puis, s'il y a plusieurs séries ou parts, les suivantes. `en_avant` : le rang (à partir de 0) de la valeur dont parle le titre, les autres sont grisées. Le titre du graphique est le titre de la diapositive.
