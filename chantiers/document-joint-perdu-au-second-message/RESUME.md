# Document joint perdu au second message

- **Statut** : en cours (correctif sur main, à tester en réel par Bourama)
- **Dernière mise à jour** : 2026-11-30
- **Dépôts concernés** : classinus-frontend (correctif), classinus-backend (aucun changement de code)
- **Branche(s)** : main (décision de Bourama)

## Le but, en langage clair
Quand Bourama joint un document dans le chat Classinus, le modèle doit pouvoir le retrouver tout au long de la conversation.

## Ce qui est déjà fait
- Le cas principal (document perdu au message suivant) était déjà corrigé depuis le 29/10/2026 (commit `0b056604`), toujours présent sur main et staging le 30/11. Le premier diagnostic de ce chantier ne l'avait pas vu : il ne tenait pas compte du champ `contenuEnvoye`.
- Corrigé le 30/11 sur main : le bouton « Modifier » d'une question renvoyait le texte sans ses pièces jointes ; le modèle perdait alors le document.
- Corrigé le 30/11 sur main : « Réessayer » sur une question restée sans réponse affichée avait le même défaut.
- Vérifié : contrôle des types, contrôles avant construction, tests « historique des branches » et « reprise du flux ». Pas encore testé à l'écran.

## Ce qui reste à faire
1. Test réel par Bourama : joindre un document, poser deux questions ; puis modifier la question qui porte le document.
2. Si le problème revient au simple second message, noter l'heure, l'appareil (site, application Android, PC) et le modèle choisi, pour retrouver la conversation.

## Décisions prises par Bourama
- Le correctif se fait sur main.
- Il refuse que le texte du document soit renvoyé à chaque message (le bloc léger suffit).

## Points ouverts
- La cause du cas observé par Bourama n'est pas prouvée : aucune conversation récente avec ce défaut n'a été retrouvée dans les bases (recherche sur son compte).
- Une application installée construite avant le 29/10 garderait l'ancien défaut (à confirmer).
- Une image jointe à une question modifiée repart avec son lien, mais n'est pas analysée une nouvelle fois.
- Filet côté serveur : non fait, à décider seulement si le problème revient.

## Pour l'IA qui reprend ce chantier
Détails dans `diagnostic.md`. Ne pas réappliquer le correctif du 29/10, il est déjà là (`contenuEnvoye` dans `components/chat/ChatIA.tsx`).
