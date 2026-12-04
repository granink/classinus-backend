/*
Exécution de code (04/12/2026, demande de Bourama) : une commande peut durer jusqu'à 180 secondes
(au lieu de 60) et le téléchargement d'un fichier produit jusqu'à 120 secondes et 100 Mo.
Références : E2B laisse 60 s par défaut mais n'impose pas de plafond, les outils d'agents de code
proposent en général 2 minutes par défaut et 10 minutes au maximum. 180 s reste prudent pour la
réservation de budget et le délai de l'appel (300 s, voir core/mcp_tools.py).

Cette migration ne fait que desserrer des plafonds : l'ancien code (qui plafonne à 60 s de lui-même)
continue de fonctionner tant que le nouveau n'est pas déployé. Elle est réexécutable.
*/

ALTER TABLE public.execution_code_configuration
    DROP CONSTRAINT IF EXISTS execution_code_configuration_max_command_seconds_60_check;
ALTER TABLE public.execution_code_configuration
    DROP CONSTRAINT IF EXISTS execution_code_configuration_max_command_seconds_180_check;
ALTER TABLE public.execution_code_configuration
    ADD CONSTRAINT execution_code_configuration_max_command_seconds_180_check
    CHECK (max_command_seconds BETWEEN 1 AND 180);

ALTER TABLE public.execution_code_configuration
    DROP CONSTRAINT IF EXISTS execution_code_configuration_max_download_seconds_60_check;
ALTER TABLE public.execution_code_configuration
    DROP CONSTRAINT IF EXISTS execution_code_configuration_max_download_seconds_120_check;
ALTER TABLE public.execution_code_configuration
    ADD CONSTRAINT execution_code_configuration_max_download_seconds_120_check
    CHECK (max_download_seconds BETWEEN 1 AND 120);

-- La fonction de réservation plafonnait la durée d'une commande à 60 s en dur : on aligne sur 180 s.
DO $$
DECLARE
    definition text;
BEGIN
    definition := pg_get_functiondef('public.execution_code_reserver(uuid,text,text)'::regprocedure);
    IF position('LEAST(c.max_command_seconds, 60)' IN definition) > 0 THEN
        EXECUTE replace(definition, 'LEAST(c.max_command_seconds, 60)', 'LEAST(c.max_command_seconds, 180)');
    END IF;
END
$$;

UPDATE public.execution_code_configuration
SET max_command_seconds = 180,
    max_download_seconds = 120,
    max_download_bytes = 104857600,
    updated_at = now()
WHERE id = true;
