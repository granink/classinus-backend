# Chantier : document joint perdu au second message

Nom du dossier : `chantiers/document-joint-perdu-au-second-message`
(présent dans classinus-frontend et classinus-backend, même contenu)

## Problème signalé (Boumi, 30/11/2026)
Dans le chat Classinus, on joint un document, le modèle le traite au premier message,
puis au deuxième message il répond qu'il n'a pas le document.

## État
- Diagnostic : fait, sur le code réel de main.
- Correctif : PAS encore appliqué. Décision de Boumi : le faire sur main.
- À vérifier avant ou après le correctif : alleger_historique_ancien (backend) n'a pas encore été lu.

## Contexte
Depuis le 27/10/2026 (demande de Boumi), un document joint n'est plus lu à l'envoi.
Le message part avec un petit bloc :
`[Document joint : nom]` / `Contenu non lu (infos)` / `[Lien réel du fichier : url]`
Le modèle décide ensuite de le lire avec l'outil `lire_document_conversation`, qui demande ce lien réel.
Le backend ne branche cet outil que s'il retrouve le bloc dans le message courant ou dans l'historique
(`document_joint_present`, core/lecture_document_conversation.py, appelé dans core/main.py).

## Cause trouvée
Dans components/chat/ChatIA.tsx, le message utilisateur affiché est créé avec `content: texte`, sans le bloc.
Le bloc n'est ajouté qu'à la copie envoyée au serveur (`texteEnrichi`) et n'est jamais remis dans le message en mémoire.
Au tour suivant, `historiquePourApi` reprend `m.content`, donc sans bloc. Le serveur n'utilise que l'historique
envoyé par le frontend. Résultat : plus de lien, plus de marque « document joint », outil non branché,
le modèle dit ne pas avoir le document.
Le serveur enregistre bien la version avec le bloc en base : après rechargement de la page, l'historique vient
de la base et contient le bloc. Ce point n'a pas été testé en réel.
Le même défaut existe sur « Réessayer » (ChatIA.tsx, utilise `messageUtilisateur.content`).

## Correctif prévu (petit)
Après la préparation des fichiers, mettre le contenu enrichi (avec le bloc) dans le message utilisateur en mémoire,
pour que l'historique du tour suivant soit identique à ce qui est en base.
On ne renvoie jamais le texte du document, seulement le bloc de 3 à 4 lignes.
L'affichage ne doit pas changer (la bulle masque déjà ces blocs au rechargement, BulleMessage.tsx, extraireUneBloc).

## Filet possible côté backend (à décider)
Retrouver les documents joints de la conversation depuis la base, brancher l'outil et réinjecter nom et lien,
sans dépendre de l'historique envoyé par le frontend.

## Fichiers concernés
- classinus-frontend : components/chat/ChatIA.tsx, lib/preparerPiecesJointes.ts, components/chat/BulleMessage.tsx
- classinus-backend : core/main.py, core/lecture_document_conversation.py, core/historique_conversation.py,
  core/historique_outils.py, core/outils_lecture_document.py, api/chat.py, core/persistance_echanges.py
