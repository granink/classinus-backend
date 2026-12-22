# Logo des sites publiés (22/12/2026)

Demande : les sites créés par Classinus n'ont pas de logo dans le navigateur.

Fait : favicon embarqué à la publication (publication_page_workspace.py), consigne au modèle
(outils_execution_code.py), reprise du logo sur la page publique, sinon initiale colorée
(classinus-frontend : lib/logoSite.ts, components/partage/useLogoSite.ts).

Vérifié : types du frontend, 21 tests de publication, essai d'embarquement.

Reste : pousser sur staging (les deux dépôts), puis vérifier en ligne.
