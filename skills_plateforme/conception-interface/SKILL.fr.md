> [English version](./SKILL.md) · **Version française**

---
name: "Conception d'interface"
description: "Méthode officielle Classinus pour concevoir une page web, un site ou une interface d'application avec un vrai parti pris visuel plutôt qu'un modèle générique. À lire avant d'écrire du HTML, du CSS ou du JavaScript pour une page, un site, un tableau de bord ou un petit outil."
---

# Conception d'interface

À utiliser quand l'utilisateur veut une page web, une page d'accueil, un site, un tableau de bord, un écran d'application ou un petit outil réalisé en HTML, CSS et JavaScript. Ne l'utilise pas pour un court extrait de code que tu expliques seulement dans la réponse.

## 1. Cadrer avant de coder

S'il manque quelque chose d'essentiel (but, public, langue, contenu disponible), pose une seule question courte. Sinon, énonce tes hypothèses en une ligne et construis. Le vrai contenu vaut mieux que des textes provisoires : utilise les textes, noms et chiffres de l'utilisateur, dans sa langue. N'utilise jamais de faux texte du type lorem ipsum.

## 2. Choisir une direction et s'y tenir

Choisis une direction visuelle claire (éditoriale, calme, ludique, technique, audacieuse...) et applique-la partout. Un résultat générique est un résultat où rien n'a été choisi : dégradés violets par défaut, cartes arrondies identiques, un titre centré sur une vague accroche.

- **Couleur** : une couleur dominante, un accent, des neutres teintés plutôt que du gris pur. Définis-les une seule fois comme variables CSS.
- **Typographie** : deux familles au plus (une pour les titres, une pour le texte), une échelle claire avec un fort contraste entre les niveaux, une longueur de ligne confortable (environ 60 à 75 caractères) et un bon interligne. Donne toujours une liste de polices de secours, car une police qui ne se charge pas ne doit pas casser la mise en page.
- **Espace** : une seule échelle d'espacements (multiples de 4 ou 8 px), des marges généreuses, des alignements cohérents.
- **Détail** : un élément mémorable (une forme, une texture, une disposition inhabituelle) plutôt que dix décorations.

## 3. Liste de contrôle qualité

- **Adaptatif** : conçois d'abord pour un téléphone étroit (environ 360 px), puis pour les grands écrans. Inclus `<meta name="viewport" content="width=device-width, initial-scale=1">`. Aucun défilement horizontal. Zones tactiles d'au moins 44 px.
- **Accessible** : HTML sémantique (`header`, `main`, `nav`, vrais éléments `button`), contraste du texte d'au moins 4,5:1, focus visible, texte alternatif sur les images, étiquettes sur les champs, attribut `lang`.
- **Mouvement** : transitions courtes (150 à 300 ms) quand quelque chose s'ouvre, se ferme ou change. Rien n'apparaît ni ne disparaît brutalement. Respecte `prefers-reduced-motion`.
- **États** : conçois les états de chargement, de vide et d'erreur. Une zone blanche est un bug.
- **Textes prêts à traduire** : si la page peut être multilingue, garde tous les textes visibles dans un seul objet ou dictionnaire, pas éparpillés dans le code.
- **Thèmes clair et sombre** : par défaut, le site fonctionne dans les deux et suit le thème de l'appareil du visiteur. Définis chaque couleur une seule fois avec `light-dark()`, mets `color-scheme: light dark` sur `:root`, et laisse `:root[data-theme="light"]` et `:root[data-theme="dark"]` forcer un seul thème. Ajoute toujours un bouton clair/sombre visible (icône lune ou soleil, avec un `aria-label`) qui pose `data-theme` sur `<html>`, pour que le visiteur choisisse lui-même ; garde le choix dans `localStorage` dans un `try/catch`. Vérifie que le texte, les bordures, les champs, les logos et les images restent lisibles dans les deux thèmes. Garde un seul thème, sans bouton et sans règle `light-dark()` ni `prefers-color-scheme`, quand l'utilisateur a demandé des couleurs précises ou quand le design ne marche que dans un thème (un jeu, une affiche, une invitation). Le contrôle de publication regarde aussi la version sombre et exige le bouton.
  ```css
  :root{color-scheme:light dark;--bg:light-dark(#fff,#14110f);--text:light-dark(#1c1a16,#f5f0e6)}
  :root[data-theme="light"]{color-scheme:light}
  :root[data-theme="dark"]{color-scheme:dark}
  ```
  ```js
  const racine = document.documentElement;
  bouton.addEventListener("click", () => {
    const sombre = racine.dataset.theme ? racine.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    racine.dataset.theme = sombre ? "light" : "dark";
    try { localStorage.setItem("theme", racine.dataset.theme); } catch (e) {}
  });
  ```
- **Images** : ajoute des images toi-même, sans attendre qu'on te le demande, dès qu'elles améliorent la page (bandeau, produits, lieux, personnes, sujets). N'invente jamais de lien. Ordre : les fichiers fournis par l'utilisateur, puis `rechercher_image` (garde seulement les résultats qui correspondent vraiment). Si rien de pertinent n'en sort, cherche des images sur un site d'images gratuites. Exemples de sites gratuits (cette liste n'est qu'un exemple, pas une limite) : unsplash.com (fichiers sur images.unsplash.com), burst.shopify.com (fichiers sur burst.shopifycdn.com), stocksnap.io (fichiers sur cdn.stocksnap.io), pxhere.com (fichiers sur c.pxhere.com et get.pxhere.com), kaboompics.com, picjumbo.com, lifeofpix.com (site sur www.lifeofpix.com, fichiers sur cdn.lifeofpix.com), negativespace.co, gratisography.com (ludique), et commons.wikimedia.org pour les vrais lieux et personnes (fichiers sur upload.wikimedia.org). Ces sites sont normalement déjà autorisés sur le serveur : utilise-les directement, sans rien demander à l'utilisateur. Tu peux aussi choisir tout autre site d'images gratuit et légal qui convient mieux à la demande. Avant de télécharger depuis un site, vérifie qu'il est joignable (la liste des sites autorisés dans la description des outils réseau, ou l'action `network`). Seulement pour un site absent de cette liste, dis avec tes propres mots dans le chat lequel tu veux utiliser, puis appelle `demander_acces_reseau` (il demande la confirmation de l'utilisateur). Si une image est sur un autre domaine (un CDN), vérifie et demande aussi celui-là. Télécharge chaque image choisie dans le workspace (`run_command`, moins de 2 Mo chacune), ouvre-la avec `voir_image`, garde seulement celles qui conviennent, et utilise des chemins relatifs. Mets le crédit en pied de page quand la licence l'exige. `generer_image` est faible : seulement pour des pages légères et ludiques, jamais pour un contenu sérieux.
- **Vidéos** : une vidéo doit mériter sa place, n'en ajoute jamais juste pour décorer.
  - Vidéo libre de banque (fond d'en-tête ou de page d'accueil en boucle, courte illustration) : cherche avec `rechercher_video_libre` (requête en anglais), garde uniquement les résultats qui correspondent vraiment, et utilise l'adresse exacte du champ `fichier`, jamais une adresse écrite de mémoire. Utilise `<video autoplay muted loop playsinline preload="metadata" poster="...">`, avec le fichier `fichier_leger` comme source pour les écrans étroits quand il existe. Garde-la silencieuse et courte, ne pose jamais de texte important dessus sans un voile contrasté, et fais en sorte que la page reste lisible et complète si la vidéo ne se charge pas. Retire `autoplay` pour les visiteurs qui ont `prefers-reduced-motion`. Dans le pied de page, ajoute un lien visible pour chaque fournisseur utilisé, avec le texte et l'adresse du champ `mention` du résultat.
  - Vidéo YouTube, quand la personne en demande une ou quand elle aide vraiment (un tutoriel, une conférence, une démonstration) : trouve-la avec `rechercher_video` et prends l'identifiant exact de la vidéo dans son adresse. Intègre-la avec `<iframe src="https://www.youtube-nocookie.com/embed/ID" title="..." loading="lazy" allowfullscreen referrerpolicy="strict-origin-when-cross-origin">` dans une boîte 16:9 adaptable (`aspect-ratio: 16 / 9`, pleine largeur, coins arrondis comme le reste de la page), jamais en lecture automatique. Mets toujours un simple lien « Voir sur YouTube » juste en dessous, pour que la vidéo reste accessible si l'intégration est refusée. N'intègre jamais une vidéo que la personne n'a pas demandée juste pour remplir, et dis à la personne quand tu en as ajouté une.
- **Dépendances** : préfère du HTML, du CSS et du JavaScript simples. Si une bibliothèque est vraiment nécessaire, dis laquelle et pourquoi.

## 4. Livrer

Mets le point d'entrée dans `index.html` à la racine et utilise des chemins relatifs.

- Code source à télécharger (un ou plusieurs fichiers) : `generer_code` avec `nom_projet` et `fichiers`, un dictionnaire `{chemin: contenu}`. Un seul fichier est renvoyé directement, plusieurs deviennent un zip.
- Site statique en zip à héberger ailleurs : `generer_site_zip`, mêmes paramètres.
- Lien en ligne : l'action `publier_page` de `gerer_execution_code`, sur la page `.html` écrite dans le workspace, seulement si elle est disponible. Sinon, dis-le et propose le zip.
- Publication : `publier_page` ouvre la page sur téléphone et sur ordinateur et renvoie la capture avec les défauts trouvés. Corrige tout défaut, puis rappelle `publier_page` avant de donner le lien.

Tu ne peux pas voir la page rendue sauf si tu l'as vraiment ouverte. Relis donc ton code pour repérer les chemins cassés, les balises non fermées et les textes alternatifs manquants, et dis que tu ne l'as pas vue.

Termine par une phrase sur les choix de design et propose un ou deux ajustements concrets.
