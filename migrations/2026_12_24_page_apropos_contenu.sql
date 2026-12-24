-- 24/12/2026, demande de Bourama : contenu de la page À propos (français et anglais). Ensuite modifiable depuis
-- /admin/pages : « on conflict do nothing » ne réécrit jamais un texte déjà présent.
insert into public.pages_site (page, type, cle, ordre, surtitre_fr, surtitre_en, titre_fr, titre_en, texte_fr, texte_en, lien_url, lien_libelle_fr, lien_libelle_en) values
  ('apropos','entete','entete',0,null,null,
    'Les grands modèles d''IA, accessibles en Afrique','The major AI models, within reach in Africa',
    'Classinus est une IA qui réunit les grands modèles et les outils pour travailler avec eux, au même endroit.',
    'Classinus is an AI that brings together the major models and the tools to work with them, in one place.',null,null,null),
  ('apropos','bloc','essayer',1,null,null,null,null,null,null,'/','Essayer Classinus','Try Classinus'),
  ('apropos','bloc','pourquoi',2,null,null,'Pourquoi Classinus','Why Classinus',
    'Les grands modèles d''IA sont dispersés, avec un compte et un abonnement chez chacun, et payer depuis l''Afrique est souvent difficile. Classinus les réunit au même endroit.',
    'The major AI models are scattered, with a separate account and subscription for each, and paying from Africa is often difficult. Classinus brings them together in one place.',null,null,null),
  ('apropos','bloc','faire',3,null,null,'Ce que tu peux faire','What you can do',null,null,null,null,null),
  ('apropos','bloc','faire-modeles',4,null,null,'Choisir ton modèle','Choose your model','Des modèles de plusieurs fournisseurs, au choix selon la tâche.','Models from several providers, picked to suit the task.',null,null,null),
  ('apropos','bloc','faire-recherche',5,null,null,'Rechercher','Research','Le web, les images, les vidéos, les publications scientifiques et les livres.','The web, images, videos, scientific papers and books.',null,null,null),
  ('apropos','bloc','faire-documents',6,null,null,'Créer des documents','Create documents','PDF, Word, Excel, PowerPoint et plus encore.','PDF, Word, Excel, PowerPoint and more.',null,null,null),
  ('apropos','bloc','faire-code',7,null,null,'Programmer','Write code','Écrire et exécuter du code dans un espace isolé.','Write and run code in an isolated workspace.',null,null,null),
  ('apropos','bloc','faire-applications',8,null,null,'Relier tes outils','Connect your tools','GitHub, Notion, Vercel, Supabase et tes propres serveurs MCP.','GitHub, Notion, Vercel, Supabase and your own MCP servers.',null,null,null),
  ('apropos','bloc','faire-images',9,null,null,'Générer images et vidéos','Generate images and videos','Avec le catalogue d''effets Higgsfield, depuis Classinus.','With the Higgsfield effects catalogue, from inside Classinus.',null,null,null),
  ('apropos','bloc','fondateur',10,'Fondé par','Founded by','Bourama Diarra','Bourama Diarra',null,null,'https://www.linkedin.com/in/bouramadiarra','Son LinkedIn','His LinkedIn'),
  ('apropos','bloc','contact',11,null,null,'Suis-nous et écris-nous','Follow us and get in touch','Les nouveautés sur nos réseaux, et WhatsApp pour nous parler directement.','News on our social accounts, and WhatsApp to talk to us directly.',null,null,null),
  ('apropos','bloc','reseau-linkedin',12,null,null,null,null,null,null,'https://www.linkedin.com/company/classinus/','LinkedIn','LinkedIn'),
  ('apropos','bloc','reseau-x',13,null,null,null,null,null,null,'https://x.com/Classinus','X','X'),
  ('apropos','bloc','reseau-facebook',14,null,null,null,null,null,null,'https://www.facebook.com/profile.php?id=61597407200097','Facebook','Facebook'),
  ('apropos','bloc','reseau-whatsapp',15,null,null,null,null,null,null,'https://wa.me/21623814609','WhatsApp','WhatsApp')
on conflict (page, cle) do nothing;

update public.pages_site set
  texte_fr = 'Ce qu''est Classinus, pourquoi il existe et comment nous joindre.',
  texte_en = 'What Classinus is, why it exists and how to reach us.'
where page = 'apropos' and cle = 'seo' and texte_fr is null;
