-- Textes légaux du 7 décembre 2026 (audit de confidentialité, ordres de Bourama), français et anglais.
-- Legal texts of 7 December 2026 (privacy audit), French and English.
--
-- FR : politique de confidentialité mise à jour (fournisseurs d'IA actuels, journal de sécurité conservé, suppression
-- du compte, plaintes de droit d'auteur, âge minimum), conditions d'utilisation (âge minimum) et politique de droit
-- d'auteur (données des plaintes). L'âge minimum est écrit une seule fois par texte, dans la section "Âge minimum" /
-- "Minimum age" : pour le changer, modifier le chiffre 15 dans ces sections (table contenu_legal, Supabase).
-- EN: updated privacy policy, terms of use and copyright policy. The minimum age is written once per text, in the
-- "Minimum age" section: to change it, edit the number 15 in those sections (table contenu_legal, Supabase).
-- Les colonnes titre_en et contenu_markdown_en sont créées par 2026_12_07_suppression_compte_atomique.sql.

update public.contenu_legal set
  titre = 'Politique de confidentialité',
  contenu_markdown = $fr$## Qui est responsable

Cette page concerne le service Classinus, qui en est l'éditeur.

## Les informations que tu nous donnes

Pour créer ton compte, tu indiques ton nom et ton adresse e-mail, et tu choisis un mot de passe. Tu peux aussi te connecter avec Google. Tu peux changer ton mot de passe dans les paramètres.

## Ton profil

Ton profil peut contenir un nom affiché, une bio, une photo, une matière, des informations de contact et un site web. Tu choisis si ton profil est public.

## Tes conversations et ta mémoire

Les messages que tu échanges avec Classinus sont enregistrés et rattachés à ton compte. Classinus garde aussi une mémoire de ce qui t'aide à progresser, rattachée à ton compte.

## Le temps d'écran sur mobile

Si tu utilises l'application mobile, le nom des applications et leur durée d'utilisation par jour sont synchronisés avec ton compte.

## Tes documents

Les documents que tu ajoutes à ta bibliothèque sont enregistrés. Ceux que tu publies dans la bibliothèque publique sont visibles par tout le monde. Voir les [conditions d'utilisation](/cgu).

## Les services d'IA que nous utilisons

Pour répondre à tes demandes, Classinus envoie ta conversation (tes messages, les fichiers et les résultats d'outils qu'elle contient) et les consignes et la mémoire utiles à ta demande au fournisseur du modèle que tu choisis : Anthropic (Claude), OpenAI (GPT), Google (Gemini), xAI (Grok), DeepSeek, Meta, Z.ai, Alibaba (Qwen) ou NVIDIA. Certains modèles sont servis par Vultr ou Baseten. Selon les outils que tu utilises, d'autres services reçoivent ce qui leur est nécessaire, par exemple pour la recherche sur le web, la génération d'images, de vidéos ou de voix, ou l'exécution de code.

Nous ne transmettons ni ton identifiant de compte ni ton adresse e-mail à ces fournisseurs, mais ce que tu écris dans une conversation leur est envoyé : n'y mets pas ce que tu ne veux pas partager. Chaque fournisseur applique sa propre politique de confidentialité.

## Journal de sécurité

Pour la sécurité du service, nous gardons un journal des actions sensibles (connexion, suppression de compte, signalements, etc.). Quand tu supprimes ton compte, ce journal n'est plus relié à ton compte, mais la ligne de suppression garde ton adresse e-mail.

## Signalements de droit d'auteur

Quand une personne signale un contenu, nous gardons son nom, son adresse e-mail et son message pour traiter la plainte et garder une trace de la décision. Si cette personne a un compte Classinus et le supprime, ses coordonnées sont remplacées dans la plainte, et la plainte elle-même est conservée.

## Supprimer ton compte

Tu peux supprimer ton compte dans les paramètres. Toutes les données liées à ton compte sont alors supprimées en une seule opération : si elle échoue, rien n'est supprimé et tu peux réessayer. Font exception le journal de sécurité et les plaintes décrits plus haut. Tu peux aussi télécharger tes données avant.

## Âge minimum

Classinus est réservé aux personnes d'au moins 15 ans. Entre 15 et 18 ans, utilise Classinus avec l'accord d'un parent ou d'un représentant légal. Si tu as moins de 15 ans, ne crée pas de compte.

## Contact

Pour toute question sur tes données, écris à boumiservice@gmail.com.$fr$,
  titre_en = 'Privacy policy',
  contenu_markdown_en = $en$## Who is responsible

This page is about the Classinus service, which is its publisher.

## The information you give us

To create your account, you give your name and your e-mail address, and you choose a password. You can also sign in with Google. You can change your password in the settings.

## Your profile

Your profile can contain a display name, a bio, a photo, a subject, contact details and a website. You choose whether your profile is public.

## Your conversations and your memory

The messages you exchange with Classinus are saved and linked to your account. Classinus also keeps a memory of what helps you progress, linked to your account.

## Screen time on mobile

If you use the mobile app, the names of apps and how long you use them each day are synchronized with your account.

## Your documents

The documents you add to your library are saved. Those you publish in the public library are visible to everyone. See the [terms of use](/cgu).

## The AI services we use

To answer your requests, Classinus sends your conversation (your messages, and the files and tool results it contains) and the instructions and memory that are useful for your request to the provider of the model you choose: Anthropic (Claude), OpenAI (GPT), Google (Gemini), xAI (Grok), DeepSeek, Meta, Z.ai, Alibaba (Qwen) or NVIDIA. Some models are served by Vultr or Baseten. Depending on the tools you use, other services receive what they need, for example for web search, image, video or voice generation, or code execution.

We do not send your account identifier or your e-mail address to these providers, but what you write in a conversation is sent to them: do not put in it what you do not want to share. Each provider applies its own privacy policy.

## Security log

For the security of the service, we keep a log of sensitive actions (sign-in, account deletion, reports, etc.). When you delete your account, this log is no longer linked to your account, but the deletion entry keeps your e-mail address.

## Copyright reports

When a person reports a content, we keep their name, their e-mail address and their message to handle the complaint and keep a record of the decision. If that person has a Classinus account and deletes it, their contact details are replaced in the complaint, and the complaint itself is kept.

## Deleting your account

You can delete your account in the settings. All the data linked to your account is then deleted in a single operation: if it fails, nothing is deleted and you can try again. The security log and the complaints described above are the exceptions. You can also download your data first.

## Minimum age

Classinus is reserved for people aged 15 or older. Between 15 and 18, use Classinus with the agreement of a parent or legal guardian. If you are under 15, do not create an account.

## Contact

For any question about your data, write to boumiservice@gmail.com.$en$,
  updated_at = now()
where cle = 'confidentialite';

update public.contenu_legal set
  contenu_markdown = replace(contenu_markdown,
    E'## Utiliser Classinus correctement',
    E'## Âge minimum\n\nClassinus est réservé aux personnes d''au moins 15 ans. Entre 15 et 18 ans, utilise Classinus avec l''accord d''un parent ou d''un représentant légal. Si tu as moins de 15 ans, ne crée pas de compte.\n\n## Utiliser Classinus correctement'),
  titre_en = 'Terms of use',
  contenu_markdown_en = $en$## Your account

You are responsible for the security of your account and for everything that happens in it. Do not share your password.

## Minimum age

Classinus is reserved for people aged 15 or older. Between 15 and 18, use Classinus with the agreement of a parent or legal guardian. If you are under 15, do not create an account.

## Using Classinus properly

It is forbidden to use Classinus for anything illegal, to harass or abuse other people, to try to compromise the security of the service or to disrupt it on purpose.

## The AI's answers

Classinus uses artificial intelligence. Its answers can contain mistakes or inaccuracies: check important information. Classinus is a tool to help you learn, it does not replace your teacher.

## What you can publish

The public library lets any signed-in user add a document (name, description, file) that everyone can see.

By adding a document, you guarantee that:
- you hold the rights to this document, or you have explicit permission to share it;
- this document does not infringe any copyright or intellectual property of a third party.

## What is forbidden

It is forbidden to upload books, textbooks, articles or any other protected content without the permission of its author or publisher.

## Moderation

We reserve the right to remove any content without notice, and to suspend or ban an account in case of repeated infringement. See the [copyright policy](/copyright) for the reporting procedure.

## Changes

These terms may change. If you keep using Classinus after a change, you accept the updated terms.

## Contact

For any question, write to boumiservice@gmail.com.$en$,
  updated_at = now()
where cle = 'cgu' and contenu_markdown not like '%## Âge minimum%';

update public.contenu_legal set
  contenu_markdown = replace(contenu_markdown,
    E'## Récidive',
    E'## Tes données de signalement\n\nLe nom, l''adresse e-mail et le message que tu donnes dans un signalement servent à traiter la plainte et à garder une trace de la décision. Si tu as un compte Classinus et que tu le supprimes, tes coordonnées sont remplacées dans la plainte, qui est conservée.\n\n## Récidive'),
  titre_en = 'Copyright policy',
  contenu_markdown_en = $en$## Report a content

If you are the author, the publisher or the rights holder of a content published without permission in the public library or in a shared program of Classinus, you can report it with the form available on each document.

## Procedure

1. The report is received.
2. An administrator checks it.
3. If the infringement is confirmed: the document is removed and the contributor is informed.

## Your report data

The name, e-mail address and message you give in a report are used to handle the complaint and to keep a record of the decision. If you have a Classinus account and you delete it, your contact details are replaced in the complaint, which is kept.

## Repeat offences

1st incident: warning and removal. 2nd incident: temporary suspension. 3rd incident: permanent ban.

## Contact

For any question, use the report form on each document concerned.

You can also write to boumiservice@gmail.com.$en$,
  updated_at = now()
where cle = 'copyright' and contenu_markdown not like '%## Tes données de signalement%';
