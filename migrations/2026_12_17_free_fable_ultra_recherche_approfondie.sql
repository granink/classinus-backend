/*
  Page des abonnements et abonnement minimum d'un modele (17/12/2026, demande de Bourama).

  1. Colonne modeles_llm.abonnement_min : un modele peut exiger un abonnement precis en plus de son groupe.
     Claude Fable 5.2 n'est plus ouvert qu'a Ultra (Max ouvre les autres modeles Elite). Le serveur lit la colonne
     (core/fournisseurs_llm.py, _abonnement_atteint) : le modele reste visible grise avec le verrou pour les
     autres abonnements, et le serveur refuse de l'envoyer.
  2. Tableau de comparaison : une colonne Free en plus de Pro, Max et Ultra (texte attente_comp_colonnes), des lignes
     reecrites avec une valeur par colonne, la recherche approfondie (2 par mois en Free, augmentee en Pro, illimitee
     en Max et Ultra), les sources citees et un detail par format de document.
  3. Textes des cartes : Fable 5.2 reserve a Ultra, recherche approfondie, plus de mention d'exploration web profonde.
  Etape sans danger pour le serveur deja en ligne : on ajoute une colonne, rien n'est retire. Relancer ce fichier
  est sans danger (mises a jour sur conflit, remplacements qui ne trouvent plus leur texte ne changent rien).
*/

alter table public.modeles_llm
  add column if not exists abonnement_min text references public.abonnements (cle);

comment on column public.modeles_llm.abonnement_min is
  'FR : abonnement minimum exige par ce modele (cle de la table abonnements, par exemple ultra), en plus de son groupe. Vide : le groupe seul decide. EN: minimum plan this model requires (key of the abonnements table, for example ultra), on top of its group. Empty: the group alone decides.';

update public.modeles_llm set abonnement_min = 'ultra', updated_at = now() where modele_id = 'claude-fable-5-2';

/* Colonnes du tableau : une valeur par colonne dans chaque ligne. */
insert into public.textes_modeles_llm (cle, langue, texte) values
  ('attente_comp_colonnes', 'fr', 'Free|Pro|Max|Ultra'),
  ('attente_comp_colonnes', 'en', 'Free|Pro|Max|Ultra'),

  ('attente_comp_fonctions_lignes', 'fr', $t$Chat sur le web, l'application Android et l'application Windows#oui#oui#oui#oui|Recherche sur le web, d'images et de vidéos, avec galerie#oui#oui#oui#oui|Sources citées dans les réponses, avec extraits et liens#oui#oui#oui#oui|Recherche approfondie#2 par mois#Augmentée#Illimitée#Illimitée|Articles scientifiques, livres numériques et documents d'archives#oui#oui#oui#oui|Lecture de PDF et de documents scannés (OCR) sans limite#oui#oui#oui#oui|Bibliothèque, dossiers et recherche dans tes documents#oui#oui#oui#oui|Mémoire personnelle de l'IA#oui#oui#oui#oui|Skills personnalisés, catalogue public et skills trouvés sur GitHub#oui#oui#oui#oui|Modes pédagogiques, QCM et suivi de progression#oui#oui#oui#oui|Rappels et minuteurs#oui#oui#oui#oui|Documents Word : page de garde, sommaire, formules et tableaux soignés#oui#oui#oui#oui|Présentations PowerPoint : mises en page variées, décors, polices et formules#oui#oui#oui#oui|Feuilles Excel : formules recalculées, graphiques et plusieurs feuilles#oui#oui#oui#oui|Documents PDF avec formules et images, et LaTeX compilé avant livraison#oui#oui#oui#oui|Aperçu de tes documents Word, Excel et PowerPoint dans l'application#oui#oui#oui#oui|Sites web simples, mise en ligne et pages de profil publiques#oui#oui#oui#oui|Connecteurs (GitHub, Notion, Railway, Vercel, Supabase, MCP, et plus)#Restreints#Restreints#Illimités#Illimités|Contexte ajouté au message depuis tes connecteurs et permissions outil par outil#oui#oui#oui#oui|Exécution de code (pandas, matplotlib, scipy, ffmpeg, Tesseract)#Restreinte#Restreinte#Illimitée#Illimitée|Questions de suite cliquables, modes de réponse et affichages riches#oui#oui#oui#oui|Agent navigateur et ordinateur#non#non#oui#oui|Voix en direct et lecture de vidéos YouTube#non#non#oui#oui|Images, vidéos, voix de synthèse et 3D#bientot#bientot#bientot#bientot$t$),
  ('attente_comp_fonctions_lignes', 'en', $t$Chat on the web, the Android app and the Windows app#oui#oui#oui#oui|Search the web, images and videos, with a gallery#oui#oui#oui#oui|Sources cited in answers, with excerpts and links#oui#oui#oui#oui|Deep research#2 per month#Increased#Unlimited#Unlimited|Scientific articles, ebooks and archive documents#oui#oui#oui#oui|Reading PDFs and scanned documents (OCR), unlimited#oui#oui#oui#oui|Library, folders and search in your documents#oui#oui#oui#oui|Personal memory for the AI#oui#oui#oui#oui|Custom skills, public catalog and skills found on GitHub#oui#oui#oui#oui|Teaching modes, quizzes and progress tracking#oui#oui#oui#oui|Reminders and timers#oui#oui#oui#oui|Word documents: cover page, table of contents, formulas and neat tables#oui#oui#oui#oui|PowerPoint presentations: varied layouts, backgrounds, fonts and formulas#oui#oui#oui#oui|Excel sheets: recalculated formulas, charts and several sheets#oui#oui#oui#oui|PDF documents with formulas and images, and LaTeX compiled before delivery#oui#oui#oui#oui|Preview of your Word, Excel and PowerPoint documents in the app#oui#oui#oui#oui|Simple websites, publishing and public profile pages#oui#oui#oui#oui|Connectors (GitHub, Notion, Railway, Vercel, Supabase, MCP, and more)#Limited#Limited#Unlimited#Unlimited|Context added to your message from your connectors and permissions tool by tool#oui#oui#oui#oui|Code execution (pandas, matplotlib, scipy, ffmpeg, Tesseract)#Limited#Limited#Unlimited#Unlimited|Clickable follow-up questions, answer modes and rich displays#oui#oui#oui#oui|Browser and computer agent#non#non#oui#oui|Live voice and YouTube video reading#non#non#oui#oui|Images, videos, synthetic voice and 3D#bientot#bientot#bientot#bientot$t$),

  ('attente_comp_modeles_lignes', 'fr', $t$Modèles Élite ({modeles:groupe_1_standard})#non#non#Sur ton crédit#Sur ton crédit|Réservé à Ultra ({modeles:reserve_ultra})#non#non#non#Sur ton crédit|Puissant ({modeles:groupe_2})#non#Sur ton crédit#Sur ton crédit#Sur ton crédit|Avancé ({modeles:groupe_3})#non#Sur ton crédit#Sur ton crédit#Sur ton crédit|Standard ({modeles:groupe_4})#non#Sur ton crédit#Sur ton crédit#Sur ton crédit|Basique, hors crédit ({modeles:groupe_5})#oui#oui#oui#oui|Repli automatique sur un modèle Basique quand le crédit est épuisé#non#oui#oui#oui|Réglage de la profondeur de réflexion selon le modèle#oui#oui#oui#oui$t$),
  ('attente_comp_modeles_lignes', 'en', $t$Elite models ({modeles:groupe_1_standard})#non#non#Using your credit#Using your credit|Reserved to Ultra ({modeles:reserve_ultra})#non#non#non#Using your credit|Powerful ({modeles:groupe_2})#non#Using your credit#Using your credit#Using your credit|Advanced ({modeles:groupe_3})#non#Using your credit#Using your credit#Using your credit|Standard ({modeles:groupe_4})#non#Using your credit#Using your credit#Using your credit|Basic, outside your credit ({modeles:groupe_5})#oui#oui#oui#oui|Automatic fallback to a Basic model when the credit is used up#non#oui#oui#oui|Reasoning depth setting, depending on the model#oui#oui#oui#oui$t$)
on conflict (cle, langue) do update set texte = excluded.texte, updated_at = now();

/* Cartes des paliers : Fable 5.2 reserve a Ultra, recherche approfondie, plus d'exploration web profonde. */
update public.textes_modeles_llm set updated_at = now(), texte = case cle || '/' || langue
  when 'attente_palier_10_points/fr' then replace(replace(replace(texte,
    '~Élite ({modeles:groupe_1}) : à partir de Max', '~Élite ({modeles:groupe_1_standard}) : à partir de Max|~Réservé à Ultra : {modeles:reserve_ultra}'),
    '~Sans voix en direct, lecture de vidéos YouTube ni exploration web profonde', '~Sans voix en direct ni lecture de vidéos YouTube'),
    'Exécution de code restreinte|', 'Exécution de code restreinte|Recherche approfondie augmentée|')
  when 'attente_palier_10_points/en' then replace(replace(replace(texte,
    '~Elite ({modeles:groupe_1}): from Max', '~Elite ({modeles:groupe_1_standard}): from Max|~Reserved to Ultra: {modeles:reserve_ultra}'),
    '~No live voice, YouTube video reading or deep web exploration', '~No live voice or YouTube video reading'),
    'Limited code execution|', 'Limited code execution|Increased deep research|')
  when 'attente_palier_17_points/fr' then replace(replace(texte,
    'Élite, sur ton crédit : {modeles:groupe_1}', 'Élite, sur ton crédit : {modeles:groupe_1_standard}|~Réservé à Ultra : {modeles:reserve_ultra}'),
    'Voix en direct, lecture de vidéos YouTube et exploration web profonde', 'Voix en direct et lecture de vidéos YouTube|Recherche approfondie illimitée')
  when 'attente_palier_17_points/en' then replace(replace(texte,
    'Elite, using your credit: {modeles:groupe_1}', 'Elite, using your credit: {modeles:groupe_1_standard}|~Reserved to Ultra: {modeles:reserve_ultra}'),
    'Live voice, YouTube video reading and deep web exploration', 'Live voice and YouTube video reading|Unlimited deep research')
  when 'attente_palier_20_points/fr' then replace(texte,
    'Voix en direct, lecture de vidéos YouTube et exploration web profonde', 'Voix en direct et lecture de vidéos YouTube|Recherche approfondie illimitée')
  when 'attente_palier_20_points/en' then replace(texte,
    'Live voice, YouTube video reading and deep web exploration', 'Live voice and YouTube video reading|Unlimited deep research')
  when 'attente_palier_10_inclus/fr' then replace(texte,
    'Connecteurs et exécution de code inclus, usage limité|', 'Connecteurs et exécution de code inclus, usage limité|Recherche approfondie augmentée|')
  when 'attente_palier_10_inclus/en' then replace(texte,
    'Connectors and code execution included, limited use|', 'Connectors and code execution included, limited use|Increased deep research|')
  when 'attente_palier_17_inclus/fr' then replace(replace(texte,
    'Exploration web profonde', 'Recherche approfondie illimitée'),
    'Les modèles les plus puissants', 'Les modèles Élite, sauf ceux réservés à Ultra')
  when 'attente_palier_17_inclus/en' then replace(replace(texte,
    'Deep web exploration', 'Unlimited deep research'),
    'The most powerful models', 'Elite models, except those reserved to Ultra')
  when 'attente_palier_20_inclus/fr' then replace(texte,
    'Accès aux nouveaux modèles dès leur arrivée', 'Modèles réservés à Ultra : {modeles:reserve_ultra}|Accès aux nouveaux modèles dès leur arrivée')
  when 'attente_palier_20_inclus/en' then replace(texte,
    'Access to new models as soon as they arrive', 'Models reserved to Ultra: {modeles:reserve_ultra}|Access to new models as soon as they arrive')
  else texte end
where cle || '/' || langue in (
  'attente_palier_10_points/fr', 'attente_palier_10_points/en', 'attente_palier_17_points/fr', 'attente_palier_17_points/en',
  'attente_palier_20_points/fr', 'attente_palier_20_points/en', 'attente_palier_10_inclus/fr', 'attente_palier_10_inclus/en',
  'attente_palier_17_inclus/fr', 'attente_palier_17_inclus/en', 'attente_palier_20_inclus/fr', 'attente_palier_20_inclus/en'
);
