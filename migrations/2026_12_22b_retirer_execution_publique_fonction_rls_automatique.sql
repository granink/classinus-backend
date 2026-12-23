-- Sécurité : la fonction du déclencheur "classinus_rls_automatique" ne doit pas pouvoir être appelée
-- depuis l'API publique (/rest/v1/rpc/activer_rls_automatiquement). Le déclencheur continue de
-- fonctionner (vérifié : une nouvelle table reçoit toujours la sécurité de lignes automatiquement).
-- Appliquée en production le 22/12/2026.
revoke execute on function public.activer_rls_automatiquement() from public, anon, authenticated;
