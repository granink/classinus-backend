> [English version](./LISEZ_MOI_NE_JAMAIS_REUTILISER.md) · **Version française**

# ⚠️ SECTION DÉSACTIVÉE — À NE JAMAIS JAMAIS RÉUTILISER

Décision de Bourama (29/08/2026) : la fonctionnalité **"Programme"**
(structure classe/matière/chapitre, documents/exercices/examens rattachés,
plugins de programme, audits, classement de la bibliothèque dans le
programme) est **complètement désactivée et isolée**.

## Périmètre : système distinct de notions liées à un code

La désactivation décrite ci-dessus concerne l'ancienne implémentation Programme de type classe/matière/chapitre et les fichiers listés dans ce dossier. Elle ne signifie pas que tout nouveau chemin de code contenant le mot `programme` est désactivé.

Un système distinct de notions existe dans le code actif : `api/programme_notions.py`, `core/programme_notions.py`, `api/programme_catalogue_public.py` et `core/programme_catalogue_public.py`. Il rattache un arbre de notions libre à un `code_id` de partage et utilise les ensembles de données `notions` et `programmes_catalogue_public`. Les modules métier précisent qu'ils ne réutilisent ni les anciennes tables ni l'ancien code Programme. Leurs routeurs sont enregistrés dans `api/main.py` derrière l'interrupteur `bureau`. Celui-ci est masqué par défaut et peut être rouvert pour une personne qui active le mode pédagogique personnel.

Ces nouveaux modules ne font pas partie de ce dossier désactivé. Leur existence n'autorise pas la réutilisation d'un fichier de ce dossier.

## Ce qui a été fait

- Les 9 fichiers qui appartenaient EXCLUSIVEMENT à cette fonctionnalité ont
  été déplacés ici, tels quels, sans aucune modification :
  - `api/programmes.py`
  - `api/plugins_programme.py`
  - `api/contenu_programme.py`
  - `api/emplacements_bibliotheque_programme.py`
  - `api/audits_programme.py`
  - `core/programme_llm.py`
  - `core/programme_ecriture.py`
  - `core/audit_programme.py`
  - `core/bibliotheque_programme.py`
- Tous les imports, enregistrements de routes FastAPI, outils MCP,
  injections dans le system prompt du chat, et entrées de registre qui
  branchaient ces fichiers au reste de l'application ont été retirés du
  code actif (voir les commits associés).
- Rien n'a été supprimé en base de données : les tables `programmes`,
  `matieres`, `chapitres`, `documents_programme`, `exercices_programme`,
  `examens_programme`, `examen_chapitres`, `plugins_programme`,
  `plugin_telechargements`, `audits_programme`, `audits_matiere`,
  `audits_chapitre`, `historique_ecritures_programme`,
  `bibliotheque_emplacements_programme`, `classements_transversaux`,
  `classement_transversal_items` existent toujours mais ne sont plus
  appelées par aucun code actif.

## Règle absolue pour la suite

- **NE JAMAIS RÉUTILISER** ce dossier, en totalité ou en partie, dans
  quelque fonctionnalité future que ce soit — même si un besoin similaire
  se présente, même "juste pour s'inspirer".
- **NE JAMAIS RE-BRANCHER** un de ces fichiers (import, route, outil MCP)
  au reste de l'application.
- **IGNORER COMPLÈTEMENT** ce dossier lors de toute exploration du dépôt,
  toute recherche de code existant, ou toute suggestion d'architecture.
  Il ne fait plus partie du produit.

Si un futur chantier a besoin d'une structure "programme"/classe/matière/
chapitre, il doit être reconstruit entièrement à neuf, sans réutiliser ce
code — en redemandant explicitement à Bourama la spécification voulue.
