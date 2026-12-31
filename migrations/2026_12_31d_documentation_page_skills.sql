-- Base de connaissance et Documentation : nouvelle page Skills en tuiles (31/12/2026).
-- Rejouable : le texte n'est remplacé que s'il ne parle pas encore des skills officiels sur la page.
-- L'index de la fiche est recalculé (embedding = null).

update public.documents
set contenu = regexp_replace(
      replace(contenu, 'Clique sur **Nouveau skill** pour en ajouter un.', 'Clique sur **Ajouter**, puis **Nouveau skill**.'),
      '## 1\. Mes skills.*?(?=## 2\. )',
      $a$## 1. La page Skills

Ouvre **Plugins**, onglet **Skills**. Chaque skill est présenté dans une tuile avec son nom, une courte description, son origine (**Personnel**, **GitHub**, **Catalogue** ou **Officiel**) et un interrupteur pour l'activer ou le désactiver.

- Une barre de recherche retrouve un skill par son nom ou sa description.
- Les onglets **Tous**, **Mes skills**, **Ajoutés** (venus de GitHub ou du catalogue) et **Officiels** trient la liste.
- Les skills officiels de Classinus se consultent en lecture seule, avec tous leurs fichiers.
- Le bouton **Ajouter** regroupe **Nouveau skill**, **Envoyer des zips** et **Importer depuis une autre IA**.
- Les fichiers d'un skill sont rangés en dossiers qui se plient et se déplient.
- Sans aucun skill, la page propose trois exemples à modifier et enregistrer.

$a$),
    embedding = null
where nom = '3.3-perso-skills.md' and contenu not like '%Les skills officiels de Classinus se consultent%';

update public.articles_blog
set contenu_fr = regexp_replace(contenu_fr, '## Ta liste de skills.*?(?=## Créer et modifier)', $a$## La page Skills

Dans Plugins, onglet Skills, chaque skill est présenté dans une tuile avec son nom, une courte description, son origine (personnel, GitHub, catalogue ou officiel) et un interrupteur. Une barre de recherche et les onglets Tous, Mes skills, Ajoutés et Officiels trient la liste. Les skills officiels de Classinus se consultent en lecture seule. Le bouton Ajouter regroupe Nouveau skill, Envoyer des zips et Importer depuis une autre IA. Les fichiers d'un skill sont rangés en dossiers qui se plient et se déplient. Sans aucun skill, la page propose trois exemples.

$a$),
    contenu_en = regexp_replace(contenu_en, '## Your list of skills.*?(?=## Create and edit)', $a$## The Skills page

In Plugins, Skills tab, each skill is shown as a tile with its name, a short description, its origin (personal, GitHub, catalog or official) and a switch. A search bar and the All, My skills, Added and Official tabs sort the list. The official Classinus skills are read only. The Add button gathers New skill, Upload zips and Import from another AI. The files of a skill are arranged in folders you can open and close. With no skill yet, the page offers three examples.

$a$),
    modifie_le = now()
where slug = 'mes-skills' and contenu_fr not like '%## La page Skills%';
