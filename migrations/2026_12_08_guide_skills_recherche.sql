/*
  08/12/2026 : guide, article 3.3 (Perso, Mes skills), section 10 sur la recherche de skills avec Classinus
  (raccourci Skills de l'écran vide du chat, liste de skills trouvés, aperçu dans le panneau de droite, ajout
  par clic de la personne), en français puis en anglais, avant la ligne "À lire aussi".
  Sans effet si la section 10 existe déjà. L'embedding est remis à vide : la boucle de vectorisation
  (core/vectorisation_documents_agent.py) le recalcule seule.
  Aucune table ni colonne ajoutée : rien à ajouter à la purge du compte ni à l'export.
*/
update public.documents
set
  contenu = replace(
    contenu,
    '*À lire aussi : **Perso** et **Communauté ' || chr(8212) || ' Skills** pour les skills publics.*',
    $section$## 10. Trouver des skills avec Classinus

Tu peux demander à Classinus de chercher des skills déjà publiés, dans le catalogue public de Classinus et sur GitHub. Le plus simple : sur l'écran vide du chat, clique sur le raccourci **Skills**. Il remplit la zone de saisie avec un message qui te demande si tu veux créer un skill ou en chercher un, puis te pose les questions utiles. Tu peux aussi le demander directement dans la conversation. Classinus ne cherche que si tu le demandes ou si tu acceptes sa proposition.

Les skills trouvés s'affichent en liste. Clique sur l'un d'eux : son aperçu s'ouvre dans le panneau à droite de la conversation, comme un fichier (sur téléphone, il prend tout l'écran). Tu y lis le skill, ses fichiers, son auteur et ses étoiles. C'est toi, et toi seul, qui cliques sur **Ajouter à mes skills** : Classinus n'ajoute jamais un skill à ta place. Ajouter deux fois le même skill ne crée pas de copie.

**À retenir :** un skill publié sur GitHub n'est pas vérifié par Classinus. Lis-le avant de l'ajouter et fais attention aux scripts qu'il contient.

## 10. Finding skills with Classinus (English version)

You can ask Classinus to search for skills that are already published, in the public Classinus catalog and on GitHub. The easiest way: on the empty chat screen, click the **Skills** shortcut. It fills the message box with a message asking whether you want to create a skill or search for one, then asks the useful questions. You can also ask directly in the conversation. Classinus only searches when you ask or when you accept its offer.

The skills found are shown as a list. Click one: its preview opens in the panel to the right of the conversation, like a file (on a phone, it takes the whole screen). There you read the skill, its files, its author and its stars. You, and only you, click **Add to my skills**: Classinus never adds a skill for you. Adding the same skill twice does not create a copy.

**Worth remembering:** a skill published on GitHub is not verified by Classinus. Read it before adding it and be careful with the scripts it contains.

$section$ || E'\n' || '*À lire aussi : **Perso** et **Communauté ' || chr(8212) || ' Skills** pour les skills publics.*'
  ),
  embedding = null
where nom = '3.3-perso-skills.md'
  and position('## 10. Trouver des skills avec Classinus' in contenu) = 0
  and position('*À lire aussi : **Perso** et **Communauté ' || chr(8212) || ' Skills** pour les skills publics.*' in contenu) > 0;
