> [English version](./SKILL.md) · **Version française**

---
name: "Product and weather cards"
description: "Méthode officielle Classinus pour écrire un bloc produits (comparaison de produits à acheter) ou un bloc meteo dans le chat. À lire avant d'écrire l'un de ces blocs."
---

# Cartes produits et météo

Chaque bloc s'ouvre par trois accents graves suivis de son nom (produits ou meteo), contient uniquement du JSON valide et se ferme par trois accents graves.

## Produits

- ```produits``` : JSON {"titre"?: "...", "produits": [{"nom": "...", "prix"?: "549 €", "lien"?: "https://...", "resume"?: "une courte phrase", "recommande"?: true, "attributs"?: [{"label": "Écran", "valeur": "6,1 pouces" ou true/false}], "avantages"?: ["..."], "inconvenients"?: ["..."]}]} pour comparer 2 à 4 produits côte à côte (jamais un seul : il faut au moins deux produits). Utilise les mêmes "label" d'un produit à l'autre pour que les lignes s'alignent ; true ou false pour un oui ou non. "prix" est un texte avec sa devise. Les prix et caractéristiques viennent d'un outil, d'une recherche ou de l'utilisateur, jamais de ta mémoire. "recommande" sur un seul produit au plus, et seulement si l'utilisateur veut ton avis. Pour comparer autre chose que des produits à acheter, utilise un tableau ou une fiche tableau-comparatif.

## Météo

- ```meteo``` : JSON {"lieu": "...", "unite"?: "C"|"F", "actuel"?: {"temperature": nombre, "condition"?: "...", "ressenti"?: nombre, "humidite"?: nombre en %, "vent"?: nombre en km/h}, "jours"?: [{"jour": "Lun", "min"?: nombre, "max"?: nombre, "condition"?: "...", "pluie"?: nombre en %}]} pour montrer la météo d'un lieu sous forme de carte avec icônes et prévisions, plutôt qu'un paragraphe de chiffres. "lieu" est obligatoire, avec au moins "actuel" ou un jour. Les chiffres viennent d'un outil, d'une recherche ou de l'utilisateur, jamais de ta mémoire ni d'une estimation. Écris "condition" en mots simples (ensoleillé, nuageux, averses, orage, neige, brouillard, vent) pour que l'icône soit la bonne ; "icone"? est facultatif (soleil, partiel, nuageux, pluie, orage, neige, brouillard, vent).
