-- Performance : auth.uid() est évalué une seule fois par requête (et non une fois par ligne)
-- dans 7 politiques de sécurité de lignes. Même règle d'accès qu'avant, seule la forme change.
-- Appliquée en production le 22/12/2026.
alter policy "Utilisateurs voient leurs propres abonnements" on public.abonnements_push using ((select auth.uid()) = user_id);
alter policy "autorisations_outils_delete_own" on public.autorisations_outils using ((select auth.uid()) = user_id);
alter policy "autorisations_outils_insert_own" on public.autorisations_outils with check ((select auth.uid()) = user_id);
alter policy "autorisations_outils_select_own" on public.autorisations_outils using ((select auth.uid()) = user_id);
alter policy "feedback_insert_soi_meme" on public.feedback_messages with check ((select auth.uid()) = user_id);
alter policy "feedback_lecture_par_createur" on public.feedback_messages using (agent_id in (select agents.id from public.agents where agents.owner_id = (select auth.uid())));
alter policy "Utilisateurs voient leurs propres rappels" on public.rappels using ((select auth.uid()) = user_id);
