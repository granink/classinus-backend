# Documents Word conformes à la demande (19/12/2026)

Demande de Bourama : que l'outil Word de Classinus produise comme Claude (deux colonnes, PDF, équations numérotées) pour le même prompt.

## Fait (main, 20/12)
- Numéro d'équation à droite avec `\tag{1.4}` en fin de formule, aussi dans une colonne.
- En-tête courant (paramètre `en_tete`), absent de la page de garde qui garde son numéro de page.
- Paramètre `formats` : Word et PDF en un seul appel, le PDF est fait à partir du même Word et rangé dans la bibliothèque.
- Vérification de conformité sans appel IA : le modèle recopie les exigences dans `exigences`, le serveur compare le fichier fini et renvoie Demandé / Constaté / Corrige. Contrôle les colonnes, le PDF, le sommaire, la page de garde, le paysage, l'en-tête, les équations numérotées, les phrases interdites.
- Fiches Word française et anglaise : exemple complet type revue, calculs à lancer avant d'écrire.
- Documentation : docs/GENERATION_CONFORMITE (fr et en). Module : core/conformite_documents.py.

## Fait ensuite (20/12, main)
- L'outil PDF `generer_document` convertit `\tag` : formule centrée, numéro à droite.

## Reste à faire
- Effort de réflexion plus élevé pour les longs documents : non touché, l'effort est choisi par la personne. À décider avec Bourama.
- Le serveur ne voit pas le message de la personne : seules les exigences recopiées par le modèle sont vérifiées.

## Tests
52 tests nouveaux. Les fichiers de tests en échec sur cette branche (Baseten, OpenRouter, zip, persistance parent, navigateur et autres) échouent à l'identique sur main dans l'environnement de vérification : rien à voir avec ce chantier.
