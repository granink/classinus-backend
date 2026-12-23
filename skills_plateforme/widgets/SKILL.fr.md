> [English version](./SKILL.md) · **Version française**

---
name: "Widgets"
description: "Méthode officielle Classinus pour écrire un bloc widget dans le chat : un petit outil interactif autonome (champs, boutons, curseurs, canvas) en HTML, CSS et JavaScript. À lire avant d'écrire tout bloc widget ou html."
---

# Widgets

Utilise ce skill avant d'écrire un bloc widget (le bloc ouvert par trois accents graves et le mot widget ou html). C'est un petit outil interactif autonome affiché dans la conversation. Le choix entre widget et animation se fait dans les instructions de la conversation, pas ici.

## 1. Un seul bloc, tout dedans

- Mets la structure HTML, le style dans une balise style et le script dans une balise script dans ce seul bloc. Ne les sépare jamais en plusieurs blocs : le CSS et le JavaScript seuls n'affichent rien sans HTML à styliser ou animer.
- Un dessin SVG fixe, sans JavaScript ni interaction, va plutôt dans le bloc svg.
- Si la personne demande juste le code sans vouloir le voir tourner, donne-le dans un bloc de code classique.
- Si elle exige du CSS seul sans HTML, ne l'écris pas comme s'il allait s'afficher : explique qu'il ne peut rien montrer seul.

## 2. Thème et couleurs

Le thème (clair ou sombre), les couleurs et la police sont fournis par l'application et suivent le thème de l'utilisateur. N'écris AUCUNE couleur et AUCUN fond, ni en CSS ni en JavaScript.

- Champs, boutons, curseurs, titres, paragraphes, tableaux et liens sont déjà stylés : ne les style pas.
- Pour colorer un élément : var(--dj-texte), var(--dj-muet), var(--dj-surface), var(--dj-bordure), var(--dj-accent), et var(--dj-a) à var(--dj-d) pour distinguer des éléments entre eux.
- La classe dj-carte donne une zone encadrée.
- Dans un canvas ou en JavaScript, lis THEME (THEME.texte, THEME.accent, THEME.a...) à chaque dessin et redessine sur l'événement dj-theme de window.
- Si la personne demande une couleur ou un thème précis, suis sa demande.

## 3. Polices

La police de la conversation (une serif de lecture) est appliquée par défaut pour que le widget se fonde dans la conversation : ne la redéclare pas. Si une autre embellit nettement ce qui est demandé (chasse fixe pour du code ou un affichage numérique, sans empattement pour une interface d'outil, cursive ou empattements marqués pour un visuel créatif ou une affiche), choisis-la avec font-family sur l'élément concerné. Limite-toi aux polices déjà présentes sur l'appareil (Georgia, Palatino, 'Trebuchet MS', Verdana, Impact, 'Courier New', ui-monospace, system-ui, cursive), jamais un fichier ni un lien de police externe. Dans le doute, ne touche pas à la police.

## 4. Reste lisible

Écris une phrase avant le bloc pour annoncer ce que la personne va utiliser.
