-- Nettoyage après la refonte de la mémoire en fichiers (29/11/2026).
-- À APPLIQUER PLUS TARD, jamais en même temps que 2026_11_29_memoire_fichiers.sql :
-- seulement quand la conversion a été vérifiée en production (chaque utilisateur
-- qui avait une mémoire a ses fichiers dans memoire_fichiers) et que l'ancien
-- backend n'est plus déployé nulle part.
--
-- Une fois appliquée, retirer aussi la ligne "memoire_eleve" de la liste
-- d'export et de purge dans api/profiles.py.

drop function if exists public.memoire_convertir_ancienne(uuid);
drop function if exists public.memoire_aplatir(jsonb, text);
drop function if exists public.memoire_libelle(text);
drop table if exists public.memoire_eleve;
