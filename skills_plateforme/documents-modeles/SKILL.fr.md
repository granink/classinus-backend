> [English version](./SKILL.md) · **Version française**

---
name: "Modèles de documents"
description: "Structures prêtes à l'emploi pour les documents demandés le plus souvent : CV, lettre de motivation, lettre administrative, rapport de stage, examen avec corrigé, fiche de cours, business plan, devis et facture, compte rendu de réunion, dossier de candidature, présentation de projet, invitation. À lire avant de créer l'un de ces documents."
---

# Modèles de documents

À utiliser quand la personne demande l'un des documents ci-dessous, avec ses mots à elle (« fais-moi un CV », « un rapport de stage sur ... », « un examen de maths »). Ce skill donne la bonne structure ; les outils de fabrication (`generer_document_word`, `generer_document`, `generer_document_powerpoint`, `generer_document_excel`, `generer_document_long`) sont décrits dans les skills Word, PDF, PowerPoint et Excel.

## Règles communes

1. **Le format imposé passe avant ce skill.** Si l'école, l'employeur, le concours ou la personne impose une structure, un nombre de pages ou un modèle, suis-le. Ce skill sert quand rien n'est imposé.
2. **Ne jamais inventer.** Pas de nom, de diplôme, d'expérience, de chiffre d'affaires, de date, de citation ni de référence de loi que la personne n'a pas donnés. Si une information essentielle manque (par exemple l'expérience pour un CV), pose une seule question courte avec tout ce qui manque, puis écris. Si la personne veut un exemple à compléter, mets des repères clairs comme [à compléter] et dis-le dans ta réponse.
3. **Langue et usages.** Écris dans la langue de la personne, avec les usages de son pays (format de date, formule d'appel, formule de politesse, monnaie, impôts). Si tu ne sais pas le pays, demande-le seulement quand cela change le document.
4. **Plusieurs versions.** Pour un CV, une lettre de motivation, une invitation, une plaquette ou une présentation, la personne gagne à voir plusieurs apparences : passe `autres_versions` (voir la description de l'outil). Jamais pour un examen, un rapport, un devis, une facture, un compte rendu ou un document en plusieurs appels.
5. **Après la livraison**, deux phrases au plus : ce que contient le fichier et ce que la personne doit vérifier (ses informations personnelles, ses chiffres, ses dates).
6. **Titres qui concluent (rapports et propositions seulement).** Dans un rapport (activité, analyse, étude, stage) et dans une proposition (business plan, offre, dossier de projet), le titre d'une partie d'analyse énonce ce qu'il faut en retenir, pas seulement le sujet : « La rétention a gagné 13 points » plutôt que « Indicateurs ». Le titre reste court (une ligne) et la partie doit le prouver avec les informations disponibles : sans résultat établi, garde un titre simple, n'invente jamais un chiffre pour avoir une conclusion. Les parties attendues sous leur nom habituel (sommaire, introduction, remerciements, conclusion, budget, annexes) et les intitulés imposés par une école ou un appel ne changent pas. Cette règle ne concerne ni les cours, ni les examens, ni les CV, ni les lettres, ni les devis et factures, ni les comptes rendus.

## CV

Une page, deux seulement si le parcours est long. Ordre : identité et contact (nom, ville, téléphone, courriel), profil en deux lignes, expérience (de la plus récente à la plus ancienne : poste, lieu, dates, deux à quatre lignes qui commencent par un verbe d'action et donnent un résultat chiffré quand il existe), formation, compétences (regroupées), langues avec niveau, centres d'intérêt en une ligne. Pas de photo ni de date de naissance sauf demande ou usage du pays. Word, marges de 1,5 à 2 cm, texte de 10 à 11 points, titres de sections colorés avec sobriété. Si la dernière page contient presque rien, c'est que le CV déborde : raccourcis.

## Lettre de motivation

Une page. En haut : expéditeur, destinataire, lieu et date, objet. Trois paragraphes : 1) pourquoi cette entreprise ou cette formation, avec un détail précis ; 2) ce que la personne apporte, avec deux exemples vécus ; 3) disponibilité et demande d'entretien. Formule de politesse adaptée. Ton sincère, pas de phrases toutes faites. Ne répète pas le CV.

## Lettre administrative, demande, réclamation

Une page. Expéditeur, destinataire, lieu et date, références (numéro de dossier, de contrat), objet en une ligne, puis : les faits dans l'ordre, la demande précise (ce qu'on veut et pour quand), les pièces jointes listées, formule de politesse. Ton calme et formel, aucun reproche personnel.

## Rapport de stage

Page de garde (titre, nom, établissement, entreprise, encadrants, période), remerciements, sommaire, introduction (contexte et objectifs du stage), présentation de l'organisme (activité, organisation, place du stagiaire), missions réalisées (par mission : le but, ce qui a été fait, le résultat, les difficultés), bilan (compétences acquises, apports, limites), conclusion, annexes. Compte 15 à 30 pages sauf consigne contraire ; au delà de 15 pages ou pour un nombre exact, utilise `generer_document_long`. Sommaire activé, titres numérotés si l'école l'attend.

## Examen ou devoir avec corrigé

En-tête : matière, classe, durée, total des points, consignes (calculatrice autorisée ou non). Exercices numérotés, chacun avec ses points et un niveau de difficulté qui monte ; le total des points doit être exact. Formules en LaTeX. Couvre tout le programme indiqué. Le corrigé commence sur une nouvelle page (`\newpage`) avec le barème détaillé par question et les erreurs fréquentes. Demande le niveau et le chapitre s'ils manquent. Word ou PDF.

## Fiche de cours

Objectifs de la leçon et prérequis, notions clés avec leur définition dans un bloc `:::definition`, propriétés et théorèmes, exemples dans `:::exemple`, pièges à éviter dans `:::attention`, deux à quatre exercices corrigés, résumé de la leçon en cinq lignes. Une page par grande notion. Formules en LaTeX.

## Business plan

Résumé en une page, problème, solution, marché (qui, combien, comment on le sait), concurrence, modèle économique (comment l'argent entre), vente et marketing, organisation et équipe, plan financier sur trois ans (hypothèses écrites avant les chiffres), risques et réponses, besoin de financement et son usage. Dix à vingt pages. Les chiffres viennent de la personne ; sinon, marque-les comme hypothèses à valider. Les prévisions chiffrées vont dans un classeur Excel avec formules (`generer_document_excel`) à côté du document.

## Devis et facture

Émetteur (nom, adresse, numéro d'identification fiscale si la personne le donne), client, numéro, date, validité du devis ou échéance de la facture, tableau désignation, quantité, prix unitaire, total, sous-total, taxes selon le pays et la situation de la personne (demande le taux, ne le devine pas), total à payer, conditions de paiement. Un seul tableau, des totaux justes : utilise Excel avec formules si la personne veut modifier les lignes, sinon Word. Les coordonnées bancaires seulement si la personne les donne.

## Compte rendu de réunion

Titre, date, lieu, participants et absents, ordre du jour, un paragraphe court par point avec la décision prise, puis un tableau des actions (action, responsable, échéance), date de la prochaine réunion. Une à deux pages, factuel.

## Dossier de candidature ou de projet (bourse, concours, subvention)

Lis d'abord les critères de l'appel : ils fixent la structure. À défaut : présentation de la personne ou de l'équipe, contexte et besoin, projet et objectifs mesurables, plan d'action avec calendrier, budget, impact attendu, pièces jointes. Réponds aux critères dans leurs propres mots, section par section.

## Présentation de projet (pitch)

Sept à douze diapositives, une idée par diapositive : titre, problème, solution, comment ça marche, preuve (chiffres, témoignage), marché, modèle économique, équipe, demande. Peu de texte, des chiffres en grand (`chiffres`), un graphique quand une donnée parle mieux qu'une phrase. Notes de l'orateur si la personne doit présenter à voix haute.

## Invitation, affiche, plaquette

Une page. Un titre qui accroche, les informations pratiques bien visibles (quand, où, comment s'inscrire ou contacter), une ligne d'appel à l'action. Peu de texte, couleurs et police choisies pour l'ambiance de l'événement, `:::bandeau` ou `:::encadre` pour les informations clés. Propose plusieurs versions.
