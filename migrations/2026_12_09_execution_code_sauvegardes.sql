/*
Sauvegarde automatique du workspace d'exécution de code (09/12/2026, demande de Bourama).

Problème : le workspace peut se fermer, être recréé vide ou perdre ses fichiers, et l'élève perd son travail.
Solution : une copie du dossier de travail est gardée hors du workspace (stockage R2, dans des morceaux),
puis rechargée automatiquement quand le workspace est recréé ou vidé.

Valeurs voulues par Bourama (09/12/2026) : 200 Mo au maximum par copie, 30 jours de conservation après la
dernière activité. Les deux valeurs se règlent dans execution_code_configuration, jamais dans le code.

Migration purement additive et réexécutable : l'ancien code continue de fonctionner sans elle.
Seul le service-role du backend utilise cette table. Pas de policy côté client.
*/

ALTER TABLE public.execution_code_configuration
    ADD COLUMN IF NOT EXISTS backup_max_bytes bigint NOT NULL DEFAULT 209715200 CHECK (backup_max_bytes >= 1048576);
ALTER TABLE public.execution_code_configuration
    ADD COLUMN IF NOT EXISTS backup_retention_days integer NOT NULL DEFAULT 30 CHECK (backup_retention_days >= 1);

CREATE TABLE IF NOT EXISTS public.execution_code_sauvegardes (
    user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    conversation_id text NOT NULL,
    generation text NOT NULL,
    nb_morceaux integer NOT NULL CHECK (nb_morceaux >= 1),
    taille_octets bigint NOT NULL CHECK (taille_octets >= 0),
    empreinte text NOT NULL,
    sauvegarde_le timestamptz NOT NULL DEFAULT now(),
    expire_le timestamptz NOT NULL,
    PRIMARY KEY (user_id, conversation_id)
);

CREATE INDEX IF NOT EXISTS idx_execution_code_sauvegardes_expire
    ON public.execution_code_sauvegardes(expire_le);

ALTER TABLE public.execution_code_sauvegardes ENABLE ROW LEVEL SECURITY;
GRANT ALL ON TABLE public.execution_code_sauvegardes TO service_role;

UPDATE public.execution_code_configuration
SET backup_max_bytes = 209715200,
    backup_retention_days = 30,
    updated_at = now()
WHERE id = true;
