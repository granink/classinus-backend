/*
  11/12/2026 : guide de la conversation (article 1.6 de la base de connaissance, table documents),
  mis à jour pour le nouvel onglet Prompts du panneau « / » et du bouton « Ajouter du contexte ».

  Ce qui change dans l'article : les cinq onglets (Skills, Connecteurs, Ressources, Prompts, Bibliothèque)
  au lieu de quatre, en français et en anglais (section 4, menu +, et section 9, panneaux « / » et « @ »).

  Sans effet si la mise à jour a déjà été faite : chaque remplacement ne s'applique que si l'ancien texte
  est encore là. L'embedding est remis à vide : la boucle de vectorisation
  (core/vectorisation_documents_agent.py) le recalcule seule.
  Aucune table ni colonne ajoutée : rien à ajouter à la purge du compte ni à l'export.
*/
update public.documents
set
  contenu = replace(
    replace(
      replace(
        replace(
          contenu,
          $a1$Il a quatre onglets : Skills, Connecteurs, Ressources et Bibliothèque.$a1$,
          $b1$Il a cinq onglets : Skills, Connecteurs, Ressources, Prompts et Bibliothèque. L'onglet Prompts liste les modèles de consigne que proposent vos applications et vos connecteurs.$b1$
        ),
        $a2$un appui ouvre un panneau avec les quatre onglets.$a2$,
        $b2$un appui ouvre un panneau avec les cinq onglets.$b2$
      ),
      $a3$It has four tabs: Skills, Connectors, Resources and Library.$a3$,
      $b3$It has five tabs: Skills, Connectors, Resources, Prompts and Library. The Prompts tab lists the prompt templates offered by your apps and connectors.$b3$
    ),
    $a4$pick a type (Skills, Connectors, Resources, Library) and then an item; on a phone, a tap opens one panel with the four tabs.$a4$,
    $b4$pick a type (Skills, Connectors, Resources, Prompts, Library) and then an item; on a phone, a tap opens one panel with the five tabs.$b4$
  ),
  embedding = null
where nom = '1.6-classinus-utiliser-la-conversation.md'
  and (contenu like '%quatre onglets%' or contenu like '%four tabs%');
