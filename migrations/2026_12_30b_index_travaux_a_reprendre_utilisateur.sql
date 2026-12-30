-- 30/12/2026, demande de Bourama : l'audit de performance de Supabase signale que la clé étrangère
-- travaux_a_reprendre_user_id_fkey n'a pas d'index qui la couvre (l'index existant commence par genre).
-- Sans lui, supprimer un compte ou lister les travaux d'une personne parcourt toute la table.
-- Sans risque : table petite, création sans effet sur les données, relançable sans erreur.
create index if not exists travaux_a_reprendre_user_id_idx on public.travaux_a_reprendre (user_id);
