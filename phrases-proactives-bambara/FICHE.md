# phrases-proactives-bambara

Dernier commit : ce89e5732759213d37159b2e51c847c64234d8d9
Date : 2026-11-22
Point de départ dans main : bb89c3ab347a1a27d428d75a78f12385ee58e555

## Changements

1. Parcours de paiement : textes du formulaire et du consentement sans annoncer qu'on previendra (2026-11-19)
1. Textes des abonnements : reperes {modeles:<palier>} remplis depuis la vraie table des paliers, plus de listes de modeles ecrites a la main (2026-11-19)
1. Voix bambara : ajout de la voix ElevenLabs au service de voix, configurée comme Gemini (2026-11-20)
1. Service de boites : la limite ne compte que les boites en marche, defauts releves (200 boites, 10 navigateurs), 0 = sans limite, nettoyage des boites arretees depuis 7 jours (2026-11-20)
1. GPT-6.2 Astra et Sol remplacent GPT-6 Astra et GPT-6.1 Sol, Gemini 3.5 Flash-Lite masque (efforts, repli, tests, migration) (2026-11-20)
1. Gemini 4 Neon au palier max, Argon au palier premium, Hydrogen au palier pro (repli en dur, migration) (2026-11-20)
1. Textes des abonnements : listes de modeles remplacees par les reperes {modeles:<palier>} (migration appliquee sur la prod et le staging) (2026-11-21)
1. Textes des abonnements : reperes {modeles:palier} a la place des noms de modeles ecrits a la main (migration) (2026-11-21)
1. Remove student-first assumptions from general Classinus prompts (2026-11-21)
1. Repositionnement : libelle anglais Live message to the user, Google retire des connecteurs annonces dans la migration (2026-11-21)
1. Textes des abonnements : Frontiere devient Elite, titres des logos (migration appliquee sur le staging) (2026-11-21)
1. Migration repositionnement : appliquee aussi a la production (2026-11-21)
1. Fusion de messages-limites-explicites avec les limites traduites en français et en anglais (2026-11-21)
1. Textes des abonnements : libelle des pastilles d'entreprises (migration appliquee sur le staging) (2026-11-21)
1. Textes des abonnements : Railway a la place de Google dans les connecteurs (migration appliquee sur la prod et le staging) (2026-11-21)
1. Word et PowerPoint simples enrichis : listes, tableaux, gras, italique, liens, notes, graphiques, 16:9 (2026-11-21)
1. Prompt : le modele connait le bloc svg (dessin vectoriel affiche dans le fil) (2026-11-21)
1. Page bambara : profils, historique des conversations et éléments gardés (tables, routes, purge, export, tests, docs) (2026-11-22)
1. Six nouveaux skills officiels (PDF, lecture de PDF, fichiers joints, interface, creation de skills, Google Workspace), en anglais et en francais (2026-11-22)
1. Travail sur les documents joints : modifier un fichier, outils PDF (2026-11-22)
1. Skills PDF et lecture : accord avec les nouveaux outils (2026-11-22)
1. Synchronisation des skills officiels au démarrage du serveur (Railway n'est plus utilisé, plus rien ne la lançait) (2026-11-22)
1. Page bambara : phrases proactives, table, route et fabrication de l'audio (2026-11-22)
