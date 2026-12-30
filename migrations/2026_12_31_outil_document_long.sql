-- generer_document_long (17/12/2026) n'avait aucune ligne dans registre_outils_plateforme : le serveur ne le
-- proposait donc jamais au modèle, et tout long document passait par generer_document_word.
insert into registre_outils_plateforme (nom_outil, categorie, nom_serveur, disponible)
values ('generer_document_long', 1, 'generation', true)
on conflict (nom_outil) do update set disponible = true, nom_serveur = 'generation';
