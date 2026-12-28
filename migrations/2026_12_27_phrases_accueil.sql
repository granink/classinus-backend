-- 27/12/2026, demande de Bourama : les phrases d'accueil du chat et du tableau de bord viennent de la base.
-- Modifiables depuis Supabase, sans toucher au code. {p} marque la place du prénom.
create table if not exists public.phrases_accueil (
  id uuid primary key default gen_random_uuid(),
  ordre integer not null unique,
  texte_fr text not null check (char_length(texte_fr) between 1 and 120),
  texte_en text not null check (char_length(texte_en) between 1 and 120),
  texte_nom_fr text check (texte_nom_fr like '%{p}%'),
  texte_nom_en text check (texte_nom_en like '%{p}%'),
  actif boolean not null default true,
  check ((texte_nom_fr is null) = (texte_nom_en is null))
);

alter table public.phrases_accueil enable row level security;
drop policy if exists phrases_accueil_lecture_publique on public.phrases_accueil;
create policy phrases_accueil_lecture_publique on public.phrases_accueil for select using (actif);

insert into public.phrases_accueil (ordre, texte_fr, texte_en, texte_nom_fr, texte_nom_en) values
  (10, 'Les documents, c''est ma spécialité.', 'Documents are my specialty.', null, null),
  (20, 'Créons quelque chose d''incroyable ensemble.', 'Let''s create something amazing together.', '{p}, créons quelque chose d''incroyable ensemble.', '{p}, let''s create something amazing together.'),
  (30, 'Presque tout ce que fait Claude, je le fais.', 'Almost everything Claude does, I do too.', null, null),
  (40, 'Plusieurs modèles d''IA, un seul endroit.', 'Many AI models, one place.', null, null),
  (50, 'Word, Excel, PowerPoint, PDF : je maîtrise.', 'Word, Excel, PowerPoint, PDF: I''ve mastered them.', '{p}, Word, Excel, PowerPoint ou PDF ?', '{p}, Word, Excel, PowerPoint or PDF?'),
  (60, 'Tu l''imagines, je le construis.', 'You imagine it, I build it.', null, null),
  (70, 'Demande un document, repars avec le fichier.', 'Ask for a document, leave with the file.', null, null),
  (80, 'Code, sites, documents, recherche : tout ici.', 'Code, websites, documents, research: all here.', null, null),
  (90, 'DeepSeek, Qwen, GLM : à toi de choisir.', 'DeepSeek, Qwen, GLM: your pick.', null, null),
  (100, 'Donne-moi ton idée la plus folle.', 'Give me your wildest idea.', null, null),
  (110, 'Un rapport à rendre ? Je m''en occupe.', 'A report due? Leave it to me.', 'Un rapport à rendre, {p} ? Je m''en occupe.', 'A report due, {p}? Leave it to me.'),
  (120, 'Un gros défi ? J''adore ça.', 'A big challenge? I love those.', 'Un gros défi, {p} ? J''adore ça.', 'A big challenge, {p}? I love those.'),
  (130, 'Je code, je cherche, je rédige, je crée.', 'I code, I search, I write, I create.', null, null),
  (140, 'Change de modèle quand tu veux.', 'Switch models whenever you like.', null, null),
  (150, 'Une présentation qui marque, ça te dit ?', 'How about a presentation people remember?', null, null),
  (160, 'Rien n''est trop ambitieux. On commence ?', 'Nothing is too ambitious. Shall we start?', null, null),
  (170, 'Excel avec de vraies formules, évidemment.', 'Excel with real formulas, of course.', null, null),
  (180, 'Un site web ? Je te le construis.', 'A website? I''ll build it for you.', '{p}, un site web ? Je te le construis.', '{p}, a website? I''ll build it for you.'),
  (190, 'Choisis ton modèle, je fais le reste.', 'Pick your model, I''ll do the rest.', '{p}, choisis ton modèle, je fais le reste.', '{p}, pick your model, I''ll do the rest.'),
  (200, 'Qu''est-ce qu''on construit aujourd''hui ?', 'What are we building today?', 'Qu''est-ce qu''on construit aujourd''hui, {p} ?', 'What are we building today, {p}?'),
  (210, 'Ton idée en PowerPoint, en une demande.', 'Your idea as a PowerPoint, in one request.', null, null)
on conflict (ordre) do nothing;
