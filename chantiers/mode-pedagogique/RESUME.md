# Mode pédagogique

- **Statut** : prêt à fusionner, en attente de la décision de Bourama (fusion dans staging)
- **Dernière mise à jour** : 2026-12-03
- **Dépôts concernés** : classinus-backend, classinus-frontend, Supabase (Staging et production)
- **Branche(s)** : `mode-pedagogique` dans les deux dépôts, `main` intacte

## Le but, en langage clair
Un bouton « Mode pédagogique » dans Paramètres > Préférences, visible par tout le monde. Quand une personne l'active, elle retrouve le Bureau, les écrans de codes, les rubriques d'aide liées, les modes pédagogiques du chat et le réglage « Je suis prof ». Le réglage ne concerne que son propre compte.

## Ce qui est déjà fait
- Supabase : colonne `mode_pedagogique_actif` (éteinte par défaut) sur le profil, présente sur Staging et en production.
- Serveur : routes, outils de l'IA, consignes, bibliothèque reçue par code, fiches de connaissance, guide et audit hebdomadaire suivent le réglage de la personne.
- Interface : bouton, réaffichage du menu Bureau, des codes, de l'aide, des modes du chat et du réglage « Je suis prof ».
- 03/12 : vérification des types de l'interface sans erreur, textes anglais du bouton, de ses messages et des réglages « Je suis prof » ajoutés, tests serveur concernés tous réussis (192).

## Ce qui reste à faire
- Fusion dans staging (accord de Bourama à demander pour cette branche).
- Vérification en conditions réelles après mise en ligne : activer le bouton, recharger la page, le désactiver.

## Décisions prises par Bourama
- Le bouton est visible par tout le monde, le réglage est personnel.
- Aucun blocage du chat d'un mineur sans code, même bouton activé (volontaire).

## Points ouverts
- Les pages publiques `/decouvrir`, le plan du site, `llms.txt` et le serveur MCP public restent masqués pour tous, et les index d'outils de l'IA gardent leur description actuelle : à confirmer si c'est voulu.
- Les lignes « Mode pédagogique » et « Modes ressources » du réglage du chat sont maintenant cachées tant que le bouton est éteint (elles étaient visibles alors que le serveur refusait déjà leurs routes) : à valider.

## Pour l'IA qui reprend ce chantier
Re-synchroniser les deux dépôts avant tout, puis relire `lib/sectionsMasquees.ts` et `lib/useMasquage.ts` (interface) et `core/fonctions_desactivees.py` (serveur).
