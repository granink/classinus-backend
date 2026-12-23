/*
Vidéos longues explicatives en Manim (demande de Bourama, 17/12/2026).
Déclare les quatre outils du serveur « video » comme disponibles côté plateforme : le modèle
les réclame via demander_outils (catégorie montage_video). Code : core/video_longue.py.
À appliquer sur Supabase en même temps que le déploiement du code.
Pour désactiver : UPDATE public.registre_outils_plateforme SET disponible = false WHERE nom_outil LIKE 'video_longue_%';
*/
INSERT INTO public.registre_outils_plateforme (nom_outil, categorie, nom_serveur, disponible, updated_at)
VALUES
    ('video_longue_creer', 1, 'video', true, now()),
    ('video_longue_rendre_scene', 1, 'video', true, now()),
    ('video_longue_assembler', 1, 'video', true, now()),
    ('video_longue_etat', 1, 'video', true, now())
ON CONFLICT (nom_outil) DO UPDATE SET
    categorie = EXCLUDED.categorie,
    nom_serveur = EXCLUDED.nom_serveur,
    disponible = true,
    updated_at = now();
