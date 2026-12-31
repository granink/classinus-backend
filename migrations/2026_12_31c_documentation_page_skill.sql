-- Base de connaissance et Documentation : réglage à trois choix et actions de la page d'un skill (31/12/2026).
-- Rejouable : chaque section n'est ajoutée qu'une fois. L'index de la fiche est recalculé (embedding = null).

update public.documents
set contenu = contenu || $a$

## Depuis la page d'un skill

Un skill peut être **Actif**, **Seulement à la demande** (Classinus ne l'ouvre que si tu l'ajoutes avec /) ou **Désactivé**.

- **Essayer** ouvre une discussion avec le skill déjà joint.
- **Dupliquer** crée une copie, **Télécharger** donne le skill en zip.
- **Mettre à jour** apparaît quand l'auteur d'un skill ajouté depuis le catalogue a publié une nouvelle version.
- Tu peux envoyer une image ou un document dans le skill, renommer ou supprimer un fichier (sauf SKILL.md).

Avant d'ajouter un skill trouvé sur GitHub ou dans le catalogue, tu peux lire chacun de ses fichiers texte dans l'aperçu.$a$,
    embedding = null
where nom = '3.3-perso-skills.md' and contenu not like '%Seulement à la demande%';

update public.articles_blog
set contenu_fr = replace(contenu_fr, $a$## Pour aller plus loin$a$, $b$## Depuis la page d'un skill

Un skill peut être actif, seulement à la demande (Classinus ne l'ouvre que si tu l'ajoutes avec /) ou désactivé. Essayer ouvre une discussion avec le skill déjà joint, Dupliquer crée une copie et Télécharger le donne en zip. Mettre à jour apparaît quand l'auteur d'un skill ajouté depuis le catalogue a publié une nouvelle version. Tu peux envoyer une image ou un document dans le skill, renommer ou supprimer un fichier, sauf SKILL.md. Avant d'ajouter un skill trouvé sur GitHub ou dans le catalogue, chacun de ses fichiers texte se lit dans l'aperçu.

## Pour aller plus loin$b$),
    contenu_en = replace(contenu_en, $a$## Learn more$a$, $b$## From a skill page

A skill can be active, only when asked (Classinus opens it only if you add it with /) or disabled. Try it opens a conversation with the skill already attached, Duplicate makes a copy and Download gives it to you as a zip. Update appears when the author of a skill you added from the catalog has published a new version. You can upload an image or a document into the skill, and rename or delete a file, except SKILL.md. Before adding a skill found on GitHub or in the catalog, you can read each of its text files in the preview.

## Learn more$b$),
    modifie_le = now()
where slug = 'mes-skills' and contenu_fr not like '%seulement à la demande%';
