# Kilo AI Gateway (essai sur staging, 29/12/2026)

Demande : essayer les modèles gratuits de Kilo.

Fait : `core/fournisseur_kilo.py` ajoute le modèle « Kilo gratuit » (kilo-auto/free) quand la variable
`KILO_API_KEY` existe sur le serveur. Rien en base. Côté frontend, « kilo » est dans les deux listes de
fournisseurs de `components/chat/barre/reglagesReponse.ts`.

Reste : poser `KILO_API_KEY` sur le serveur de staging uniquement, puis essayer dans le chat.

À savoir : 200 requêtes par heure et par adresse IP, et certains modèles gratuits gardent les données.
Pas pour les vrais utilisateurs.

## 30/12/2026
Essai réussi sur staging : Kilo a répondu (journal « [ROUTE KILO] kilo a repondu »).
`KILO_API_KEY` est posée sur staging. Le premier refus (422) venait de l'adresse : la bonne est
https://ai-gateway.kilo.ai/api/v1. Reste à voir : les jetons comptés à 0, et la mise en production (non demandée).

30/12 : le vrai modèle choisi par kilo-auto/free est signalé sous la réponse (même mécanisme que
openrouter/free) et noté dans les journaux (« Modèle réel derrière »). À vérifier sur staging : Kilo
renvoie-t-il bien le nom du modèle dans le champ « model » ?

30/12 : choix de l'effort de réflexion ajouté (low, medium, high). Corrigé aussi : le chemin texte
seul ne transmettait pas l'effort et cachait le vrai modèle. Effet réel de l'effort non vérifié.
