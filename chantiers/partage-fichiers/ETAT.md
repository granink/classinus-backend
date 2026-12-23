# Partage par lien des fichiers générés (19/12/2026)

Demande de Bourama : pouvoir partager un document ou fichier généré par Classinus, avec un lien qui porte le nom, l'aperçu et le type dans l'image d'aperçu des messageries.

## Fait (main)
- Type de partage `fichier` : le code du partage est un JSON {url, nom, extension}. Seules les adresses du stockage de Classinus sont acceptées.
- Image d'aperçu `/api/partages-visuels/<id>/image` : première page du document (PDF, Word, Excel, PowerPoint, image) + badge du type + nom. Préparée en arrière-plan au moment du partage, gardée dans le stockage (bucket `partages_apercus`). Sans première page possible : badge et nom seulement.
- Les aperçus des sites, animations et dessins ne changent pas.
- Frontend : bouton Partager dans l'en-tête du lecteur de fichiers et dans les aperçus du fil ; page publique avec aperçu du fichier, bouton Télécharger et bouton Ouvrir Classinus.
- Base : contrainte `partages_visuels_type_check` élargie (production et staging).

## Pas fait
- Images générées : pas de bouton Partager (elles ont leur propre fonctionnement).
- Staging n'a pas l'aperçu des liens de main : à reprendre quand staging reçoit main.
