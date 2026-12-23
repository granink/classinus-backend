# Mes créations : noms, recherche et recherche d'historique (21/12/2026)

Demande de Bourama. Poussé directement sur main (ses mots : « main »).

## Côté serveur (ce dépôt)
- `GET /api/creations/index?type=animation|fiche` : id et titre de toutes les créations du type (api/creations.py). Titre d'une fiche : `titre`, sinon `racine` (carte mentale). Titre d'une animation : premier `titre: '...'` trouvé dans son code, sinon aucun. Plafond : 8 paquets de 100 réponses, `complet=false` si dépassé.
- `GET /api/historique/{agent_id}/fils-recherche?q=` : recherche dans les titres de tout l'historique, sans accents ni majuscules, 100 résultats au plus (api/historique.py). Les titres sont calculés à partir du premier message, donc relus par paquets (20 paquets de 50 au plus).

## Côté site (classinus-frontend)
- Mes créations : barre de recherche à droite et toujours en haut, sur les trois onglets. Colonne des noms à droite sur ordinateur, bouton Noms sur téléphone (animations et fiches). Sur Sites la recherche filtre les cartes.
- Historique : bouton Rechercher sous le bouton Créer (barre d'ordinateur, tiroir du chat, menus du téléphone).

## À vérifier en production
Défilement : la barre doit rester en haut sur ordinateur et téléphone. Une animation sans `titre` s'affiche « Sans titre ».
