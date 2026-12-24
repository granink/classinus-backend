> [English version](./PRESENTATIONS_HTML.md) · **Version française**

# Présentations PowerPoint dessinées en HTML 

Le modèle dessine chaque diapositive en HTML (1280 x 720). Le serveur la convertit en PowerPoint modifiable. C'est la chaîne de l'outil `generer_document_powerpoint` du chat (`service.py`, `modele_classinus.py`). Les longs documents (`generer_document_long`) gardent l'ancien générateur.

| Fichier | Rôle |
|---|---|
| `core/presentation_html/guide.fr.md`, `guide.md` | Consignes au modèle : bonnes pratiques, à éviter, contraintes techniques. Aucune mise en page imposée |
| `core/presentation_html/convertir.py` | Lecture de la réponse, rendu sans écran, conversion par dom-to-pptx (MIT) |
| `core/presentation_html/objets_natifs.py` | Graphiques PowerPoint aux données modifiables |

Les tableaux HTML deviennent des tableaux PowerPoint. Le texte, les formes et les notes de l'orateur restent modifiables.

**Installation :** `npm install` dans `core/presentation_html`, puis Chromium de Playwright. La variable `PRESENTATION_BUNDLE` permet de désigner un autre fichier. L'image Docker les installe.

**Sécurité :** la page interdit les scripts du modèle et tout accès réseau. Seules les images intégrées sont lues.

## Chaîne complète (lots 4 à 6)

| Fichier | Rôle |
|---|---|
| `chaine.py` | `creer` et `modifier` : plan, diapositives en parallèle, reprise, deux corrections au plus |
| `controle.py`, `apercu.py` | Contrôles automatiques, puis images du vrai fichier (LibreOffice) pour la relecture |
| `modele_fourni.py` | Modèle PowerPoint de la personne (16:9 repris en entier, sinon couleurs et polices seulement) |
| `mouvements.py` | Transitions et apparitions au clic |

Le modèle est fourni par l'appelant : `appeler(consignes, message, images)`. Limite : une modification repart du HTML d'origine, les retouches faites à la main dans PowerPoint ne sont pas reprises.
