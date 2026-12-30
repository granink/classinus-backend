# Z.ai gratuit (essai sur staging, 30/12/2026)

Demande : ajouter Z.ai sur staging.

Fait : `core/fournisseur_zai_gratuit.py` ajoute le modèle GLM-4.5 Flash (fournisseur « Z.ai Free ») quand la
variable `ZAI_API_KEY` existe sur le serveur. Rien en base. Le fournisseur « zai » existant (GLM par Vultr)
n'est pas touché. Côté frontend, « zai_gratuit » est dans `components/chat/barre/reglagesReponse.ts`.

Reste : poser `ZAI_API_KEY` sur le serveur de staging uniquement, puis essayer dans le chat.

À savoir : Z.ai ne publie pas ses limites. Pas d'images avec ce modèle (GLM-4.6V-Flash non branché).

## 30/12/2026
Sur staging, GLM-4.7 Flash a refusé avec un 429 (code 1305, service surchargé). Remplacé par GLM-4.5 Flash,
gratuit d'après la page de prix officielle. Un seul modèle par groupe et par fournisseur : le 4.7 est retiré.
