> [English version](./README.md) · **Version française**

# Graphiques dans Word (lot 3)

État au 24/12/2026 : fait sur la branche `chantier/graphiques-word`, pas encore fusionné.

- `core/graphiques_word.py` : un bloc `:::graphique type titre` + tableau + `:::` donne un vrai graphique Word modifiable, avec une légende numérotée. Des données inutilisables restent en tableau, avec un avertissement.
- Consignes du modèle : description de l'outil Word, rédacteur des documents longs, skill `documents-word` (deux langues).
- Limite connue : l'aperçu de secours du frontend (`ApercuWordSecours`, docx-preview) ne dessine pas les graphiques. L'aperçu normal (PDF du serveur) les dessine.
- Les lots 1 et 2 sont faits dans une autre session et touchent `core/generation_word_riche.py`.
- Avant fusion dans `main` : supprimer ce dossier, mettre à jour la fiche de la base de connaissance et la page de Documentation (français et anglais).
