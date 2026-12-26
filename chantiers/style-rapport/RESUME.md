# Style « rapport » des présentations PowerPoint

## Fait (staging, 26 décembre 2026)

Module `core/style_rapport_pptx.py`, déclaré dans `core/langages_pptx.py`. Jamais tiré au hasard : le modèle le demande.

## À faire au moment de la mise en production, puis supprimer ce dossier

La base de staging n'a ni fiches ni pages de documentation : ces textes vont dans la base de production, avec le code.

1. Table `documents`, fiche `1.5-classinus-sorties.md` (id 40), sous « Choisir parmi plusieurs versions », puis `embedding` à null.
2. Table `articles_blog`, page `reponses-et-fichiers-crees`, `contenu_fr` et `contenu_en`, avec une question dans la FAQ.

Texte français :

> Pour une présentation, tu peux demander le style « rapport » : lettres à empattements, lignes séparées par des filets fins, graphique en anneau pour les parts d'un tout et grands numéros pour les étapes. Les couleurs s'adaptent au sujet.

Texte anglais :

> For a presentation, you can ask for the “report” style: serif type, rows separated by thin rules, a doughnut chart for parts of a whole and large step numbers. The colors adapt to the subject.

FAQ : « Puis-je avoir une présentation sobre, sans cartes ? » Réponse : « Oui, demande le style « rapport ». »
FAQ (anglais) : “Can I get a plain presentation, without cards?” Answer: “Yes, ask for the “report” style.”
