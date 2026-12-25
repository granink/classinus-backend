# Chantier PowerPoint en HTML (branche feat/powerpoint-html)

Lots : 1 prototype, 2 guide, 3 graphiques et tableaux, 4 contrôle et correction, 5 vitesse et pannes,
6 parité (modèle fourni, animations, transitions, notes, modification, longues présentations),
7 examen final, 8 mise en service (staging puis main avec accord).

Décision du 24/12 : ne pas s'appuyer sur l'ancien générateur.

## État au 24/12
Lots 1 à 3 faits. Essai sur trois sujets : conversion en 1 à 2 s, fidèle au rendu navigateur.

## Défauts relevés (à traiter au lot 4)
- Texte illisible quand une règle CSS du modèle écrase le fond d'une couverture.
- Titre sur deux lignes qui chevauche le sous-titre.
- Tableaux serrés quand le modèle annule les marges des cellules.
- Les directions visuelles se ressemblent (vert sombre, titres Cambria) : le guide est à renforcer.

## Lots 4 à 6 faits (24/12)
chaine.py, controle.py, apercu.py, modele_fourni.py, mouvements.py, messages.py. Testés avec un faux modèle seulement.
Corrigé : les notes de l'orateur des lots 1 à 3 ne passaient pas (il faut un <template data-pptx-notes>).
Jamais essayé avec un vrai modèle (pas de clé ici), ni ouvert dans le vrai PowerPoint.

## Restant
Lot 7 : une vingtaine de sujets, plusieurs modèles réels, temps et notes de Bourama.
Lot 8 : brancher `appeler` sur les modèles de Classinus, npm install dans le Dockerfile, garder le HTML source
pour les modifications, facturation des appels de relecture, staging puis main avec accord.

## Lot 8 (24/12) : branché sur le chat, fusionné dans main
`generer_document_powerpoint` utilise la nouvelle chaîne (service.py, modele_classinus.py). Images par lien,
fichiers source, modèle fourni, modification. Dockerfile : npm ci. Essayé avec le vrai serveur d'outils et un faux modèle.
Reste : l'ancien générateur sert encore à `generer_document_long` (format powerpoint). Pas de facturation propre aux
appels internes (même règle que le document long). staging n'a pas été mis à jour.

## Lot 7 (24/12) : essais réels sur le serveur
Lot 8 déployé (ba630f6). Trois sujets : gemini-helium 60 s sans défaut ; glm-5.3 107 s, un graphique
perdu (JSON illisible), deux textes peu lisibles ; claude-sonnet-5-6 échec, clé Anthropic refusée (401).
Images pas encore jugées par Bourama.
À corriger : clé Anthropic ; graphique refusé non réessayé ; contraste restant après correction ;
voit_images non renseigné pour Claude, GPT, Grok, Mistral (donc pas de relecture sur image).

## Corrections (branche fix/powerpoint-graphiques-contraste, pas encore dans main)
Graphique : apostrophes réparées, et un graphique illisible est renvoyé au modèle. Contraste : après les
corrections du modèle, texte forcé en noir ou blanc (sauf avec un modèle PowerPoint fourni).

Vue des images, sondée sur le serveur le 24/12 (rien écrit en base) : mistral-5-nano oui ; mistral-5-flash a
répondu une mauvaise couleur ; mistral-large-4 402 (crédit OpenRouter) ; Claude 401 (clé refusée) ; GPT plus
de crédit ; Grok 403.

## Retour sur l'ancien générateur (25/12)
`generer_document_powerpoint` est rebranché sur `generer_pptx` (ancien générateur), sur demande de Bourama :
le commit 4a5ba2b est annulé (outil, skill PowerPoint, Dockerfile npm ci, test remis). Le code de la chaîne HTML
reste dans `core/presentation_html`, débranché et intact, pour y revenir plus tard. Champs `images` et
`fichiers_source` non conservés (retour strict).
