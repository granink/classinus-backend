-- Trois styles de documents : libellés de la page de signatures, fiche 1.5 et page reponses-et-fichiers-crees.
INSERT INTO textes_documents (cle, langue, texte) VALUES
('signatures_titre', 'fr', 'Avis et signatures'), ('signatures_titre', 'en', 'Notice and signatures'),
('signatures_role', 'fr', 'Rôle'), ('signatures_role', 'en', 'Role'),
('signatures_nom', 'fr', 'Nom'), ('signatures_nom', 'en', 'Name'),
('signatures_date', 'fr', 'Date'), ('signatures_date', 'en', 'Date'),
('signatures_signature', 'fr', 'Signature'), ('signatures_signature', 'en', 'Signature'),
('signatures_redaction', 'fr', 'Rédaction'), ('signatures_redaction', 'en', 'Written by'),
('signatures_relecture', 'fr', 'Relecture'), ('signatures_relecture', 'en', 'Reviewed by'),
('signatures_validation', 'fr', 'Validation'), ('signatures_validation', 'en', 'Approved by')
ON CONFLICT (cle, langue) DO NOTHING;

UPDATE documents SET contenu = contenu || $t$

Pour les documents Word et PDF, Classinus dispose aussi des styles « grille » (grand titre et grands numéros de partie), « revue » (mise en page de magazine) et « dossier » (garde sobre, page de signatures, parties numérotées). Vous pouvez en demander un par son nom.$t$, embedding = NULL
WHERE nom = '1.5-classinus-sorties.md' AND contenu NOT LIKE '%styles « grille »%';

UPDATE articles_blog SET
contenu_fr = contenu_fr || $t$

Pour les documents Word et PDF, Classinus dispose aussi des styles « grille » (grand titre et grands numéros de partie), « revue » (mise en page de magazine) et « dossier » (garde sobre, page de signatures, parties numérotées). Vous pouvez en demander un par son nom.$t$,
contenu_en = contenu_en || $t$

For Word and PDF documents, Classinus also has the “grille” style (large title and large part numbers), the “revue” style (magazine layout) and the “dossier” style (plain cover, signature page, numbered parts). You can ask for one by name.$t$,
modifie_le = now()
WHERE slug = 'reponses-et-fichiers-crees' AND contenu_fr NOT LIKE '%styles « grille »%';
