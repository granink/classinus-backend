> [English version](./PRESENTATIONS_HTML.md) · **Version française**

# Présentations PowerPoint dessinées en HTML (prototype)

Le modèle dessine chaque diapositive en HTML (1280 x 720). Le serveur la convertit en PowerPoint modifiable. Cette chaîne n'est pas encore branchée sur le chat et ne remplace pas l'outil actuel.

| Fichier | Rôle |
|---|---|
| `core/presentation_html/guide.fr.md`, `guide.md` | Consignes au modèle : bonnes pratiques, à éviter, contraintes techniques. Aucune mise en page imposée |
| `core/presentation_html/convertir.py` | Lecture de la réponse, rendu sans écran, conversion par dom-to-pptx (MIT) |
| `core/presentation_html/objets_natifs.py` | Graphiques PowerPoint aux données modifiables |

Les tableaux HTML deviennent des tableaux PowerPoint. Le texte, les formes et les notes de l'orateur restent modifiables.

**Installation :** `npm install` dans `core/presentation_html`, puis Chromium de Playwright. La variable `PRESENTATION_BUNDLE` permet de désigner un autre fichier. L'image Docker n'installe pas encore ces paquets.

**Sécurité :** la page interdit les scripts du modèle et tout accès réseau. Seules les images intégrées sont lues.
