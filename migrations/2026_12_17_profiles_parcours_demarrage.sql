-- 17/12/2026, demande Bourama (parcours de démarrage de Classinus, branche
-- feat/parcours-demarrage) : l'état du parcours est gardé sur le compte, pour reprendre où la
-- personne s'était arrêtée sur n'importe quel appareil (voir api/profiles.py::ParcoursDemarrage).
--
-- parcours_demarrage : objet JSON {"etat": "en_cours" | "termine" | "reporte", "etape": n,
-- "passees": ["style", ...]}. NULL tant que la personne n'a jamais vu le parcours : le frontend
-- le lui propose alors une fois. Pas de table à purger : la colonne vit dans profiles, déjà
-- supprimée avec le compte et déjà incluse dans l'export des données.
--
-- À appliquer AVANT de déployer le backend : GET /moi/statut lit cette colonne.

ALTER TABLE public.profiles
    ADD COLUMN IF NOT EXISTS parcours_demarrage jsonb;
