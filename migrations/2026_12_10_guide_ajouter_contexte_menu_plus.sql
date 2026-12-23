/*
  10/12/2026 : guide de la conversation (article 1.6 de la base de connaissance, table documents),
  mis à jour pour le chantier du bouton « Ajouter du contexte » (poussé dans main du frontend le 10/12/2026).

  Ce qui change dans l'article :
  - section 4 (menu +) : nouvelle entrée « Ajouter du contexte » ;
  - section 6 (applications) : le bouton Applications de la barre est devenu le bouton « Ajouter du contexte »,
    qui ouvre le même panneau que « / » ; nos applications connectées sont en tête de l'onglet Connecteurs ;
  - section 9 (« / » et « @ »), en français et en anglais : l'onglet Ressources est à plat (connecteurs
    personnalisés seulement), et les éléments joints s'attachent au message à l'envoi au lieu de rester actifs
    pour toute la conversation (décision du 08/12/2026, déjà en production) ;
  - un bloc en anglais pour les sections 4 et 6, avant la ligne « À lire aussi ».

  Sans effet si la mise à jour a déjà été faite (chaque remplacement ne s'applique que si l'ancien texte
  est encore là, le bloc anglais n'est ajouté qu'une fois). L'embedding est remis à vide : la boucle de
  vectorisation (core/vectorisation_documents_agent.py) le recalcule seule.
  Aucune table ni colonne ajoutée : rien à ajouter à la purge du compte ni à l'export.
*/
update public.documents
set
  contenu = replace(
    replace(
      replace(
        replace(
          replace(
            replace(
              replace(
                replace(
                  contenu,
                  $a1$- **Localisation** : activer la prise en compte de votre position.$a1$,
                  $b1$- **Localisation** : activer la prise en compte de votre position.
- **Ajouter du contexte** : joindre à votre message des skills, des connecteurs, des ressources ou des fichiers de votre bibliothèque. Sur ordinateur, survolez l'entrée pour choisir un type puis un élément ; sur téléphone, un appui ouvre un panneau avec les quatre onglets.$b1$
                ),
                $a2$Le bouton **Applications** permet d'accéder aux applications proposées dans Classinus.$a2$,
                $b2$Le bouton **Ajouter du contexte**, dans la zone de saisie, ouvre le même panneau que la touche **/**. Vos applications connectées sont en tête de son onglet **Connecteurs**.$b2$
              ),
              $a3$Vous pouvez y retrouver les services disponibles et connecter ceux que vous souhaitez utiliser. Les applications connectées permettent de travailler avec leurs contenus et leurs fonctionnalités depuis Classinus.$a3$,
              $b3$Seules les applications déjà connectées y figurent. Elles permettent de travailler avec leurs contenus et leurs fonctionnalités depuis Classinus. Pour en connecter une nouvelle, passez par l'écran Connexions.$b3$
            ),
            $a4$Dans l'onglet Ressources, choisissez d'abord une application connectée, puis l'une de ses ressources.$a4$,
            $b4$L'onglet Ressources liste directement les ressources de vos connecteurs personnalisés connectés.$b4$
          ),
          $a5$un clic sur un connecteur, un fichier ou une ressource l'ouvre. Le panneau reste ouvert tant que vous ne cliquez pas ailleurs, et seuls les connecteurs qui ont des ressources figurent dans l'onglet Ressources. L'élément reste actif pour tout le reste de la conversation, comme une mention : Classinus en tient compte à chaque message tant que vous ne le retirez pas. Un skill, un fichier ou une ressource sont lus avant de répondre. Chaque conversation a sa propre liste, qui survit à un rechargement de la page.$a5$,
          $b5$un clic sur un connecteur, un fichier ou une ressource l'ouvre. Le panneau reste ouvert tant que vous ne cliquez pas ailleurs. À l'envoi, les éléments quittent la zone de saisie et s'attachent à votre message : ils s'affichent au-dessus du texte, un clic les ouvre, et Classinus s'en sert selon votre demande. Ils sont encore là après un rechargement de la page.$b5$
        ),
        $a6$In the Resources tab, first pick a connected app, then one of its resources.$a6$,
        $b6$The Resources tab directly lists the resources of your connected custom connectors.$b6$
      ),
      $a7$clicking a connector, a file or a resource opens it. The panel stays open until you click elsewhere, and only connectors that have resources appear in the Resources tab. The item stays active for the rest of the conversation, like a standing mention: Classinus takes it into account in every message until you remove it. A skill, a file or a resource is read before answering. Each conversation has its own list, which survives a page reload.$a7$,
      $b7$clicking a connector, a file or a resource opens it. The panel stays open until you click elsewhere. When you send, the items leave the message box and attach to your message: they appear above the text, a click opens them, and Classinus uses them according to your request. They are still there after a page reload.$b7$
    ),
    '*À lire aussi : **Classinus ' || chr(8212) || ' conversation et fonctionnalités**.*',
    $en$## 4 and 6. Add context button, menu + and Applications (English version)

The menu opened with the **+** button has an **Add context** entry. On a computer, hover it to pick a type (Skills, Connectors, Resources, Library) and then an item; on a phone, a tap opens one panel with the four tabs. The **Add context** button in the message box, which replaced the old **Applications** button, opens the same panel as typing **/**. Your connected apps are at the top of its Connectors tab; only apps you already connected appear there, and a new one is connected from the Connections screen.

$en$ || '*À lire aussi : **Classinus ' || chr(8212) || ' conversation et fonctionnalités**.*'
  ),
  embedding = null
where nom = '1.6-classinus-utiliser-la-conversation.md'
  and contenu not like '%## 4 and 6. Add context button%';
