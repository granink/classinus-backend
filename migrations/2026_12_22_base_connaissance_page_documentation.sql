-- Chaque fiche produit de la base de connaissance pointe vers sa page de Documentation (22/12/2026).
-- Les fiches sur l'histoire du projet n'ont pas de page : elles restent sans lien.
ALTER TABLE documents ADD COLUMN IF NOT EXISTS page_doc text;

UPDATE documents d SET page_doc = v.page_doc
FROM (VALUES
  ('1-classinus.md', 'utiliser-classinus'),
  ('1.1-classinus-modeles-disponibles.md', 'choisir-un-modele'),
  ('1.2-classinus-entrees.md', 'joindre-des-fichiers'),
  ('1.3-classinus-formats-reponses-affichages.md', 'reponses-et-fichiers-crees'),
  ('1.4-classinus-outils.md', 'outils-de-classinus'),
  ('1.5-classinus-sorties.md', 'reponses-et-fichiers-crees'),
  ('1.6-classinus-utiliser-la-conversation.md', 'utiliser-classinus'),
  ('11-connecter-claude.md', 'connecter-claude'),
  ('12-executeur-de-code.md', 'executeur-de-code'),
  ('13-minuteurs.md', 'minuteurs'),
  ('14-abonnements.md', 'abonnements'),
  ('2-parametres.md', 'parametres'),
  ('2.1-profil.md', 'profil'),
  ('3-perso.md', 'espace-perso'),
  ('3.1-perso-bibliotheque.md', 'bibliotheque-personnelle'),
  ('3.2-perso-produits.md', 'mes-produits'),
  ('3.3-perso-skills.md', 'mes-skills'),
  ('3.4-perso-memoire.md', 'memoire'),
  ('3.5-perso-configuration.md', 'configuration'),
  ('3.6-perso-appli-mcp.md', 'applications-et-mcp'),
  ('4-communaute.md', 'communaute'),
  ('4.1-communaute-bibliotheque.md', 'bibliotheque-publique'),
  ('4.2-communaute-produits.md', 'produits-publics'),
  ('4.3-communaute-skills.md', 'skills-publics'),
  ('5-tableau-de-bord.md', 'tableau-de-bord'),
  ('6-editeur-higgsfield.md', 'higgsfield'),
  ('7-vue-ensemble.md', 'utiliser-classinus'),
  ('9-base-de-connaissance.md', 'utiliser-classinus')
) AS v(nom, page_doc)
WHERE d.nom = v.nom;
