-- 05/12/2026, demande Bourama (modes de réponse Concis, Neutre, Détaillé dans la barre de
-- saisie, branche feat/modes-reponse-concis-neutre-detaille) : le mode choisi est gardé sur le
-- compte, pour le retrouver sur n'importe quel appareil (voir api/profiles.py::MonStatutReponse
-- et MettreAJourProfilPayload).
--
-- mode_reponse : "concis", "neutre" ou "detaille". NULL tant que la personne n'a jamais choisi :
-- le frontend garde alors "concis". Pas de table à purger : la colonne vit dans profiles, déjà
-- supprimée avec le compte et déjà incluse dans l'export des données.
--
-- À appliquer AVANT de déployer le backend : GET /moi/statut lit cette colonne.

ALTER TABLE public.profiles
    ADD COLUMN IF NOT EXISTS mode_reponse text;
