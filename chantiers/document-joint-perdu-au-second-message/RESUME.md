# Document joint perdu au second message

- **Statut** : en cours (diagnostic fait, correctif décidé sur main, pas encore appliqué)
- **Dernière mise à jour** : 2026-11-30
- **Dépôts concernés** : classinus-frontend (correctif), classinus-backend (lecture et filet possible)
- **Branche(s)** : main (décision de Bourama)

## Le but, en langage clair
Quand Bourama joint un document dans le chat Classinus, le modèle le traite au premier message, puis au deuxième message répond qu'il n'a pas le document. Le but est que le modèle puisse toujours retrouver le document joint tout au long de la conversation.

## Ce qui est déjà fait
Vérifié dans le code de main le 30/11/2026 :
- Depuis le 27/10/2026, un document n'est plus lu à l'envoi. Le message contient un petit bloc : nom, infos, « Contenu non lu » et lien réel. Le modèle lit ensuite le document avec l'outil `lire_document_conversation`, qui a besoin de ce lien.
- Le backend ne branche cet outil que s'il retrouve ce bloc dans le message courant ou dans l'historique (`document_joint_present`).
- Dans `ChatIA.tsx`, le message de l'utilisateur gardé en mémoire n'a pas le bloc (`content: texte`). Le bloc n'est ajouté qu'à la copie envoyée au serveur (`texteEnrichi`). Au tour suivant, l'historique part sans le bloc, donc sans lien, et l'outil n'est plus branché.
- Le serveur enregistre bien la version avec le bloc en base. Après rechargement de la page, l'historique en contient donc le bloc (non testé en réel).
- Le même défaut existe sur « Réessayer » (`ChatIA.tsx`, `messageUtilisateur.content`).

Détail et fichiers concernés : voir `diagnostic.md`.

## Ce qui reste à faire
1. Appliquer le correctif frontend : après la préparation des fichiers, mettre le contenu enrichi (avec le bloc) dans le message en mémoire. On ne renvoie jamais le texte du document, seulement le bloc de 3 à 4 lignes.
2. Vérifier que l'affichage de la bulle ne change pas (`BulleMessage.tsx`, `extraireUneBloc`).
3. Lire `alleger_historique_ancien` (backend) pour voir si de vieux messages perdent aussi le bloc.
4. Décider du filet côté backend (retrouver les documents joints depuis la base, brancher l'outil et réinjecter nom et lien).
5. Tester en réel : joindre un document, poser deux questions, vérifier que le modèle le relit au second message.

## Décisions prises par Bourama
- Le correctif se fait sur main.
- Il refuse que le texte du document soit renvoyé à chaque message (le bloc léger suffit).

## Points ouverts
- Faut-il aussi le filet côté backend, ou le correctif frontend suffit ?
- Le bug se produit-il aussi sur staging ? À confirmer.

## Pour l'IA qui reprend ce chantier
Relire `components/chat/ChatIA.tsx` (création de `messageUtilisateur`, `texteEnrichi`, `historiquePourApi`) et `core/lecture_document_conversation.py` sur l'état réel de main avant d'agir, car le code a pu changer. Confirmer avec Bourama avant de modifier.
