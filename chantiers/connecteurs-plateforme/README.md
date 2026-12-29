# Connecteurs proposés à tous (29/12/2026)

Ajouter un connecteur : page Connexions (compte admin), coller l'adresse. Ou en base :
`insert into public.connecteurs_plateforme (url) values ('https://...');` (nom facultatif).

Application à créer chez le fournisseur : variables Coolify `MCP_APP_<HOTE>_ID` et `_SECRET`
(les noms exacts s'affichent à l'admin), adresse de retour = URL_RETOUR_APP.

Reste à faire : essai réel en ligne ; ajout de serveurs par les utilisateurs (à voir plus tard).
Les connecteurs intégrés existants ne changent pas.
