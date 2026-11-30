# Diagnostic : document joint perdu au second message

Dossier présent dans classinus-frontend et classinus-backend, même contenu.

## Problème signalé (Bourama, 30/11/2026)
Un document est joint dans le chat, le modèle le traite au premier message, puis au second il répond qu'il ne l'a pas.

## Comment cela fonctionne
Depuis le 27/10/2026, un document n'est plus lu à l'envoi. Le message porte un petit bloc (nom, « Contenu non lu », lien réel). Le serveur branche `lire_document_conversation` s'il trouve ce bloc dans le message courant ou dans l'historique envoyé par le frontend.

## État réel du code au 30/11/2026
- Le défaut décrit au second message a existé jusqu'au 29/10. Le commit `0b056604` le corrige : `contenuEnvoye` garde le texte envoyé et sert à refaire l'historique (envoi, régénération, modification, canal en direct, rechargement).
- Une première version de ce diagnostic affirmait que le correctif manquait. C'était faux.
- Deux chemins renvoyaient encore une question sans ses blocs, corrigés le 30/11 dans `components/chat/ChatIA.tsx` : `editerMessage`, et « Réessayer » sur une question sans réponse (`envoyerMessage` avec le paramètre `questionRenvoyee`).

## Données consultées
Sur la base de production, une conversation de Bourama du 20/11 avec deux documents : le modèle les retrouvait encore plusieurs messages plus tard. Aucune conversation récente reproduisant le défaut n'a été retrouvée.

## Non vérifié
- La version réellement en ligne sur Vercel (accès à l'équipe refusé à cette session).
- Les applications installées (Android, PC).
- `alleger_historique_ancien` a été lu : il peut remplacer un très vieux message par un résumé sans le lien, seulement dans les longues conversations et jamais parmi les 4 derniers messages. Ce n'est donc pas le cas du second message, mais un document ancien d'une longue conversation peut perdre son lien (à décider).
