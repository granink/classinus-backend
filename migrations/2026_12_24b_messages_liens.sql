-- Messages envoyés par les liens d'essai « /?essai=<cle> » (News du 24/12/2026).
CREATE TABLE IF NOT EXISTS messages_liens (
  cle text PRIMARY KEY,
  message_fr text NOT NULL,
  message_en text NOT NULL
);
ALTER TABLE messages_liens ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS messages_liens_lecture_publique ON messages_liens;
CREATE POLICY messages_liens_lecture_publique ON messages_liens FOR SELECT USING (true);
REVOKE ALL ON messages_liens FROM anon, authenticated;
GRANT SELECT ON messages_liens TO anon, authenticated;

INSERT INTO messages_liens (cle, message_fr, message_en) VALUES
('word', 'Crée un document Word : un CV d''une page pour un jeune diplômé en informatique, avec des informations d''exemple que je pourrai remplacer.', 'Create a Word document: a one page résumé for a recent computer science graduate, with sample details I can replace.'),
('excel', 'Crée un classeur Excel pour suivre mon budget du mois : revenus, dépenses par catégorie, totaux avec formules et un graphique.', 'Create an Excel workbook to track my monthly budget: income, expenses by category, totals with formulas and a chart.'),
('powerpoint', 'Crée une présentation PowerPoint de 6 diapositives pour présenter un projet de boutique en ligne, avec des chiffres d''exemple et un schéma.', 'Create a 6 slide PowerPoint presentation for an online shop project, with sample figures and a diagram.'),
('pdf', 'Crée un PDF : une facture d''exemple pour une prestation de création de site web, avec le détail des lignes et le total.', 'Create a PDF: a sample invoice for building a website, with line items and the total.')
ON CONFLICT (cle) DO UPDATE SET message_fr = EXCLUDED.message_fr, message_en = EXCLUDED.message_en;

-- Documentation et base de connaissance, mises à jour avec les liens d'essai.
UPDATE articles_blog SET
  contenu_fr = replace(contenu_fr, '[Ouvrir dans l''application](/)', E'### Que font les liens d''essai des News ?\n\nUn lien d''essai ouvre une nouvelle conversation et envoie tout seul une demande préparée, par exemple la création d''un budget Excel.\n\n[Ouvrir dans l''application](/)'),
  contenu_en = replace(contenu_en, '[Open in the app](/)', E'### What do the try links in News do?\n\nA try link opens a new conversation and sends a prepared request by itself, for example to create an Excel budget.\n\n[Open in the app](/)')
WHERE slug = 'reponses-et-fichiers-crees' AND contenu_en NOT LIKE '%try links%';

UPDATE documents SET
  contenu = contenu || E'\n## Liens d''essai\n\nLa création de documents Word, Excel, PowerPoint et PDF est le point fort de Classinus. Les liens d''essai de la News à ce sujet ouvrent une nouvelle conversation et envoient tout seuls une demande préparée.\n',
  embedding = NULL
WHERE agent_id = 'clovis' AND nom = '1.5-classinus-sorties.md' AND contenu NOT LIKE '%## Liens d''essai%';
