# Chantier sections masquées, Communauté et Perso (serveur)

[English version](README.md) · **Version française**

Ouvert le 28 novembre 2026 à la demande de Bourama. Branche `feature/sections-communaute-perso`, partie de `main`, dans les deux dépôts. La demande complète, les décisions, l'état de l'interface et tout ce qui reste à faire sont dans le même dossier du dépôt `classinus-frontend`.

**La coupure côté serveur est écrite (29 novembre 2026), sans rien supprimer. Elle n'est ni relue par un tiers ni mise en ligne. Ne pas fusionner dans `main` avant cela.**

## L'interrupteur unique

`core/fonctions_desactivees.py` (`MASQUAGE`). Passer une ligne à `False` remet la partie en service. À changer en même temps que `lib/sectionsMasquees.ts` côté interface.

## Ce qui est coupé

| Quoi | Comment |
| --- | --- |
| Routes (codes, ancien contenu par matière, établissements, signalements au professeur, audits, notions et catalogue des programmes, dossiers désignés) | `api/main.py` : réponse 403 `FONCTION_INDISPONIBLE` (français et anglais) |
| Temps d'écran et dossiers du téléphone dans `api/appareils_mobiles.py` | 403 ; les actions en attente renvoient une liste vide |
| Tâches de fond (rappels, dossiers désignés, audit hebdomadaire) | Non démarrées |
| Outils de l'IA du chat | Filtrés dans `core/mcp_tools.py` ; index des catégories ajusté (`core/registre_outils.py`) |
| Serveur MCP public | Outils programme, signalements et matière active retirés |
| Codes pendant la discussion | `core/codes_partage.py`, `core/avancement_notions_ia.py`, ligne « MODE COURS » retirée |
| Documents et dossiers reçus par code | Masqués (liste, recherche, lecture, liens de partage, outils) ; rien n'est effacé |
| Aide de l'IA et guide | Les fiches `09`, `10`, `11` et `15` ne sont plus montrées |
| Mineurs sans code | Plus bloqués dans le chat |

Conservés : minuteurs, vision de l'écran sur Android, proactivité, signalement de contenu public, notifications, connexion Notion de l'application mobile. Aucun changement dans `core/purge_compte.py` ni dans l'export des données.

## Contrôles du 29 novembre 2026

* Tous les fichiers `test_*.py` et `tests/test_*.py`, lancés un par un avec `PYTHONPATH=.:core` : mêmes résultats avant et après les changements. Des échecs existaient déjà avant ce chantier.
* `tests/test_fonctions_desactivees.py` (nouveau) : réussi.
* Essai du serveur en local avec des réglages factices : routes coupées en 403, routes gardées inchangées, outils retirés.
* **Non fait** : relecture indépendante, essai réel avec un compte et une vraie base.

## À prévoir à la mise en ligne

* Corriger dans Supabase (table `documents`, base partagée avec l'application en ligne, donc **pas encore modifiée**) les passages sur les parties masquées des fiches `01`, `06`, `07`, `12`, `17`, `18` et `21`, puis refaire leur vectorisation.
* Au 28 novembre 2026, la base de production contenait 3 codes, 2 rattachements et 2 documents reçus par code (ils disparaîtront de l'écran), 0 rappel en attente, 0 mineur déclaré, 0 élément de Configuration réservé aux destinataires et lié à un code.
* `retirer_elements_destinataires_seuls` est inchangé : à décider avec Bourama.
