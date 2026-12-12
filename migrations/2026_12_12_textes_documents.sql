/*
12/12/2026, demande de Bourama : les mots que le serveur ecrit lui-meme dans les documents generes
(le titre du sommaire d'un Word, le texte d'une image indisponible) ne doivent plus etre dans le code,
mais dans Supabase.

Table textes_documents : une ligne par texte et par langue (cle, langue, texte). Lue par le backend
(core/textes_documents.py), gardee en memoire du serveur et rafraichie en arriere plan. Ecriture par
le role de service ou le SQL Supabase seulement (RLS active, aucune politique).

Regle du depot : chaque cle porte sa version francaise ET sa version anglaise.

Rejouable sans risque : la table existe deja en production et en staging, les textes deja modifies a la
main ne sont pas ecrases (ON CONFLICT DO NOTHING).
*/

CREATE TABLE IF NOT EXISTS public.textes_documents (
  cle        text        NOT NULL,
  langue     text        NOT NULL,
  texte      text        NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (cle, langue)
);

ALTER TABLE public.textes_documents ENABLE ROW LEVEL SECURITY;

COMMENT ON TABLE public.textes_documents IS
  'FR : textes ecrits par le serveur dans les documents generes (Word : sommaire, image indisponible), une ligne par texte et par langue. Lu par le backend (cache environ 5 minutes). EN: texts the server writes into generated documents (Word: table of contents, unavailable image), one row per text and per language. Read by the backend (cache of about 5 minutes).';

INSERT INTO public.textes_documents (cle, langue, texte) VALUES
  ('sommaire', 'fr', 'Sommaire'),
  ('sommaire', 'en', 'Table of contents'),
  ('image_indisponible', 'fr', '[Image non disponible : {alt}]'),
  ('image_indisponible', 'en', '[Image unavailable: {alt}]')
ON CONFLICT (cle, langue) DO NOTHING;
