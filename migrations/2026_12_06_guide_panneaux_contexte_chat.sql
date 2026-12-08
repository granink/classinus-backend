/*
  06/12/2026 (texte revu le 07/12/2026 : onglets, noms colorés, mention constante) : guide de la conversation, section sur les panneaux "/" et "@" de la barre de saisie.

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

Dans la zone de saisie, tapez **/** au début d'un mot pour ouvrir un petit panneau juste au-dessus. Il a quatre onglets : Skills, Connecteurs, Ressources et Bibliothèque. Passez d'un onglet à l'autre avec la souris, le doigt ou la touche Tab, continuez à taper pour filtrer, puis choisissez un élément avec la souris, le doigt, ou les flèches du clavier et Entrée. Dans l'onglet Ressources, choisissez d'abord une application connectée, puis l'une de ses ressources. Échap ferme le panneau.

Le nom de chaque élément choisi s'affiche dans la zone de saisie avec son icône et une petite croix pour le retirer ; un clic sur un connecteur, un fichier ou une ressource l'ouvre. Le panneau reste ouvert tant que vous ne cliquez pas ailleurs, et seuls les connecteurs qui ont des ressources figurent dans l'onglet Ressources. Il reste actif pour tout le reste de la conversation, comme une mention : Classinus en tient compte à chaque message tant que vous ne le retirez pas. Un skill, un fichier ou une ressource sont lus avant de répondre. Chaque conversation a sa propre liste, qui survit à un rechargement de la page.

Tapez **@** au début d'un mot pour changer de modèle, dans un panneau étroit lui aussi. La liste se filtre pendant la frappe. Le modèle choisi reste actif pour les messages suivants, comme avec le nom du modèle en haut de la conversation. Un modèle verrouillé mène à la page des abonnements.

Ces deux panneaux fonctionnent aussi dans la zone de saisie agrandie en plein écran.

## 9. Adding context with "/" and choosing the model with "@" (English version)

In the message box, type **/** at the start of a word to open a small panel just above it. It has four tabs: Skills, Connectors, Resources and Library. Switch tabs with the mouse, your finger or the Tab key, keep typing to filter, then pick an item with the mouse, your finger, or the arrow keys and Enter. In the Resources tab, first pick a connected app, then one of its resources. Escape closes the panel.

The name of each item you pick is shown in the message box with its icon and a small cross to remove it; clicking a connector, a file or a resource opens it. The panel stays open until you click elsewhere, and only connectors that have resources appear in the Resources tab. It stays active for the rest of the conversation, like a standing mention: Classinus takes it into account in every message until you remove it. A skill, a file or a resource is read before answering. Each conversation has its own list, which survives a page reload.

Type **@** at the start of a word to change the model, in a narrow panel too. The list filters as you type. The chosen model stays active for the following messages, like the model name at the top of the conversation. A locked model leads to the subscriptions page.

Both panels also work in the expanded full screen message box.

$section$ || E'\n' || '*À lire aussi : **Classinus ' || chr(8212) || ' conversation et fonctionnalités**.*'
    )
    else rtrim(contenu, E'\n') || E'\n\n' || $fin$## 9. Ajouter du contexte avec « / » et choisir le modèle avec « @ »

Dans la zone de saisie, tapez **/** au début d'un mot pour ouvrir un petit panneau juste au-dessus. Il a quatre onglets : Skills, Connecteurs, Ressources et Bibliothèque. Passez d'un onglet à l'autre avec la souris, le doigt ou la touche Tab, continuez à taper pour filtrer, puis choisissez un élément avec la souris, le doigt, ou les flèches du clavier et Entrée. Dans l'onglet Ressources, choisissez d'abord une application connectée, puis l'une de ses ressources. Échap ferme le panneau.

Le nom de chaque élément choisi s'affiche dans la zone de saisie avec son icône et une petite croix pour le retirer ; un clic sur un connecteur, un fichier ou une ressource l'ouvre. Le panneau reste ouvert tant que vous ne cliquez pas ailleurs, et seuls les connecteurs qui ont des ressources figurent dans l'onglet Ressources. Il reste actif pour tout le reste de la conversation, comme une mention : Classinus en tient compte à chaque message tant que vous ne le retirez pas. Un skill, un fichier ou une ressource sont lus avant de répondre. Chaque conversation a sa propre liste, qui survit à un rechargement de la page.

Tapez **@** au début d'un mot pour changer de modèle, dans un panneau étroit lui aussi. La liste se filtre pendant la frappe. Le modèle choisi reste actif pour les messages suivants, comme avec le nom du modèle en haut de la conversation. Un modèle verrouillé mène à la page des abonnements.

Ces deux panneaux fonctionnent aussi dans la zone de saisie agrandie en plein écran.

## 9. Adding context with "/" and choosing the model with "@" (English version)

In the message box, type **/** at the start of a word to open a small panel just above it. It has four tabs: Skills, Connectors, Resources and Library. Switch tabs with the mouse, your finger or the Tab key, keep typing to filter, then pick an item with the mouse, your finger, or the arrow keys and Enter. In the Resources tab, first pick a connected app, then one of its resources. Escape closes the panel.

The name of each item you pick is shown in the message box with its icon and a small cross to remove it; clicking a connector, a file or a resource opens it. The panel stays open until you click elsewhere, and only connectors that have resources appear in the Resources tab. It stays active for the rest of the conversation, like a standing mention: Classinus takes it into account in every message until you remove it. A skill, a file or a resource is read before answering. Each conversation has its own list, which survives a page reload.

Type **@** at the start of a word to change the model, in a narrow panel too. The list filters as you type. The chosen model stays active for the following messages, like the model name at the top of the conversation. A locked model leads to the subscriptions page.

Both panels also work in the expanded full screen message box.
$fin$ || E'\n',
  embedding = null
where nom = '1.6-classinus-utiliser-la-conversation.md'
  and contenu not like '%## 9. Ajouter du contexte%';
