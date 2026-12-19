# Captures de site qui rendaient le message trop lourd (19/12/2026)

## Problème
Conversation de création de site (boulangerie Pilini, compte petitboura26). Après la réponse « Je construis le site maintenant », l'IA a continué plus de 3 minutes (image corrigée, site republié, capture, réponse finale). Tout s'est affiché en direct, mais l'enregistrement a été refusé par la base (statement timeout, erreur 500 à 06:09:34) : le message à réécrire pesait plus de 5 Mo à cause des captures de site stockées dedans. La suite n'a jamais été sauvegardée, d'où ce qui manque à la réouverture. Seule écriture refusée de ce type sur 24 heures.

## Correctif (staging, commit 3c63b9d)
- core/images_historique.py : fonction images_a_garder, écarte les images intégrées (adresse commençant par data:).
- core/boucle_agent.py : l'évènement images n'écrit plus que les images à vraie adresse web, dans meta.outils et meta.segments.
- tests/test_images_historique.py : 4 tests, passent.
- Conséquence voulue : les captures restent visibles en direct, mais ne reviennent plus à la réouverture d'une conversation.

## Autre session
La branche fix/captures-gardees-une-fois (commit e624c3f) gardait la capture une seule fois (dans segments). Non fusionnée, et devenue inutile avec ce correctif, qui ne la garde plus du tout. À ne pas fusionner par-dessus.

## Reste à faire
- Récupérer la suite perdue de la conversation Pilini : elle est encore dans la base, dans les évènements du tour. Pas encore fait, en attente de l'accord de Bourama.
- Vérifier en production après passage de staging vers main.
