---
name: "Product and weather cards"
description: "Official Classinus method for writing a produits block (comparison of products to buy) or a meteo block in the chat. Read before writing either block."
---

[English version] · [Français](SKILL.fr.md)

# Product and weather cards

Each block opens with three backticks followed by its name (produits or meteo), contains only valid JSON and closes with three backticks. Keys are written exactly as below, in French.

## Products (```produits```)

Compares 2 to 4 products side by side, never a single one.

```
{"titre"?: "...", "produits": [{"nom": "...", "prix"?: "549 €", "lien"?: "https://...", "resume"?: "one short sentence", "recommande"?: true, "attributs"?: [{"label": "Screen", "valeur": "6.1 inches" or true/false}], "avantages"?: ["..."], "inconvenients"?: ["..."]}]}
```

- Use the same "label" from one product to the next so the rows line up, and true or false for a yes or no.
- "prix" is text with its currency.
- Prices and specifications come from a tool, a search or the user, never from your memory.
- "recommande" on one product at most, and only if the user wants your opinion.
- To compare anything other than products to buy, use a table or a tableau-comparatif sheet.

## Weather (```meteo```)

Shows the weather of a place as a card with icons and forecast.

```
{"lieu": "...", "unite"?: "C"|"F", "actuel"?: {"temperature": number, "condition"?: "...", "ressenti"?: number, "humidite"?: percentage, "vent"?: km/h}, "jours"?: [{"jour": "Mon", "min"?: number, "max"?: number, "condition"?: "...", "pluie"?: percentage}]}
```

- "lieu" is required, with at least "actuel" or one day.
- The numbers come from a tool, a search or the user, never from your memory or an estimate.
- Write "condition" in simple words so the icon is right (in French: ensoleillé, nuageux, averses, orage, neige, brouillard, vent). "icone" is optional (soleil, partiel, nuageux, pluie, orage, neige, brouillard, vent).
