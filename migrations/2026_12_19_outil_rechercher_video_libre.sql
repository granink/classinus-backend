-- Recherche de vidéos libres (18/12/2026, demande de Bourama) : déclare le nouvel outil
-- rechercher_video_libre comme disponible côté plateforme, même mécanisme que
-- rechercher_video (2026_10_06) et rechercher_image (2026_09_01). Sans cette ligne, l'outil
-- existe dans le code (core/outils_generation_media.py) mais n'est jamais proposé au modèle
-- (core/mcp_tools.py::lister_outils_autorises_pour_agent, catégorie 1 = "generation").
-- Le cache des outils dure 24 h : un redéploiement du backend (ou
-- forcer_rechargement_catalogue_outils) est nécessaire pour que l'outil apparaisse sans attendre.

insert into registre_outils_plateforme (nom_outil, categorie, nom_serveur, disponible, updated_at)
values ('rechercher_video_libre', 1, 'generation', true, now())
on conflict (nom_outil) do update set disponible = true, updated_at = now();
