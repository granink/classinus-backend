/*
  06/12/2026 : guide de la conversation, section sur les panneaux "/" et "@" de la barre de saisie.

  A APPLIQUER AU MOMENT DE LA FUSION dans main (chantier panneaux-contexte-chat), pas avant :
  tant que la fonctionnalité n'est pas en production, le guide ne doit pas la décrire.

  Ajoute la section 9 à l'article 1.6 de la base de connaissance (table documents), en français puis
  en anglais, avant la ligne "À lire aussi". Sans effet si la section 9 existe déjà. L'embedding est
  remis à vide : la boucle de vectorisation (core/vectorisation_documents_agent.py) le recalcule seule.
  Aucune table ni colonne ajoutée : rien à ajouter à la purge du compte ni à l'export.
*/
update public.documents
set
  contenu = case
    when position(
      ('*À lire aussi : **Classinus ' || chr(8212) || ' conversation et fonctionnalités**.*') in contenu
    ) > 0
    then replace(
      contenu,
      '*À lire aussi : **Classinus ' || chr(8212) || ' conversation et fonctionnalités**.*',
      $section$## 9. Ajouter du contexte avec « / » et choisir le modèle avec « @ »

Dans la zone de saisie, tapez **/** au début d'un mot pour ouvrir une liste juste au-dessus. Elle propose vos skills, vos applications connectées, les fichiers de votre bibliothèque et, en ouvrant une application avec la flèche, ses ressources. Continuez à taper pour filtrer la liste, puis choisissez un élément avec la souris, le doigt, ou les flèches du clavier et Entrée. Échap ferme la liste.

Les éléments choisis apparaissent au-dessus de la zone de saisie, rangés par type. Chacun se retire d'un clic, et la liste peut se replier. Ils partent avec le message en cours, puis la liste se vide. Si vous renvoyez, régénérez ou modifiez ce message, les mêmes éléments sont repris, tant que la page n'est pas rechargée.

Tapez **@** au début d'un mot pour changer de modèle. La liste se filtre aussi pendant la frappe. Le modèle choisi reste actif pour les messages suivants, comme avec le nom du modèle en haut de la conversation. Un modèle verrouillé mène à la page des abonnements.

Ces deux listes fonctionnent aussi dans la zone de saisie agrandie en plein écran.

## 9. Adding context with "/" and choosing the model with "@" (English version)

In the message box, type **/** at the start of a word to open a list just above it. It offers your skills, your connected apps, the files in your library and, by opening an app with the arrow, its resources. Keep typing to filter the list, then pick an item with the mouse, your finger, or the arrow keys and Enter. Escape closes the list.

The items you pick appear above the message box, grouped by type. Each one is removed with a click, and the list can be collapsed. They are sent with the current message, then the list is emptied. If you resend, regenerate or edit that message, the same items are reused, as long as the page is not reloaded.

Type **@** at the start of a word to change the model. The list also filters as you type. The chosen model stays active for the following messages, like the model name at the top of the conversation. A locked model leads to the subscriptions page.

Both lists also work in the expanded full screen message box.

$section$ || E'\n' || '*À lire aussi : **Classinus ' || chr(8212) || ' conversation et fonctionnalités**.*'
    )
    else rtrim(contenu, E'\n') || E'\n\n' || $fin$## 9. Ajouter du contexte avec « / » et choisir le modèle avec « @ »

Dans la zone de saisie, tapez **/** au début d'un mot pour ouvrir une liste juste au-dessus. Elle propose vos skills, vos applications connectées, les fichiers de votre bibliothèque et, en ouvrant une application avec la flèche, ses ressources. Continuez à taper pour filtrer la liste, puis choisissez un élément avec la souris, le doigt, ou les flèches du clavier et Entrée. Échap ferme la liste.

Les éléments choisis apparaissent au-dessus de la zone de saisie, rangés par type. Chacun se retire d'un clic, et la liste peut se replier. Ils partent avec le message en cours, puis la liste se vide. Si vous renvoyez, régénérez ou modifiez ce message, les mêmes éléments sont repris, tant que la page n'est pas rechargée.

Tapez **@** au début d'un mot pour changer de modèle. La liste se filtre aussi pendant la frappe. Le modèle choisi reste actif pour les messages suivants, comme avec le nom du modèle en haut de la conversation. Un modèle verrouillé mène à la page des abonnements.

Ces deux listes fonctionnent aussi dans la zone de saisie agrandie en plein écran.

## 9. Adding context with "/" and choosing the model with "@" (English version)

In the message box, type **/** at the start of a word to open a list just above it. It offers your skills, your connected apps, the files in your library and, by opening an app with the arrow, its resources. Keep typing to filter the list, then pick an item with the mouse, your finger, or the arrow keys and Enter. Escape closes the list.

The items you pick appear above the message box, grouped by type. Each one is removed with a click, and the list can be collapsed. They are sent with the current message, then the list is emptied. If you resend, regenerate or edit that message, the same items are reused, as long as the page is not reloaded.

Type **@** at the start of a word to change the model. The list also filters as you type. The chosen model stays active for the following messages, like the model name at the top of the conversation. A locked model leads to the subscriptions page.

Both lists also work in the expanded full screen message box.
$fin$ || E'\n',
  embedding = null
where nom = '1.6-classinus-utiliser-la-conversation.md'
  and contenu not like '%## 9. Ajouter du contexte%';
