> [English version](./DECISIONS_SECURITE.md) · **Version française**

# Décisions de sécurité et réglages associés

Ce document répond à un audit extérieur du 07/12/2026 (points 7 à 13). Pour chaque point : ce qui a été corrigé, ou la raison pour laquelle le choix est gardé. Une personne ou une IA qui lit le dépôt sans connaître l'histoire doit y trouver la justification.

## 7. CORS

- Corrigé. Le motif d'origines Vercel n'accepte plus `classinus-evil.vercel.app`. Il exige le nom de l'équipe Vercel à la fin de l'adresse de preview (`core/origines_cors.py`). Réglage : `CORS_EQUIPES_VERCEL` (défaut `petitbouras-projects`, liste séparée par des virgules). À mettre à jour si les projets Vercel changent d'équipe.
- Corrigé. Les méthodes et les en-têtes sont une liste explicite au lieu de `*`.
- Gardé : `allow_credentials=True`. L'authentification passe par l'en-tête `Authorization: Bearer`, pas par un cookie, donc une origine tierce ne peut pas rejouer la session de l'utilisateur.

## 8. Vérification du jeton par appel réseau

- Gardé par défaut, justifié : chaque jeton est vérifié auprès de Supabase Auth, sans mémoire entre deux requêtes, pour qu'un compte suspendu, supprimé ou déconnecté soit refusé immédiatement. La vérification n'est faite qu'une seule fois par requête HTTP (`api/auth.py`, partagée avec la limitation de débit).
- Ajouté : un levier de passage à l'échelle, `AUTH_CACHE_JETON_SECONDES` (défaut 0, plafond 60). Avec une valeur positive, un jeton validé est retenu en mémoire (clé : condensat SHA-256, jamais le jeton). Contrepartie : un compte révoqué reste accepté jusqu'à ce délai. Le code est dans `core/verification_jeton.py`, utilisé par toutes les vérifications (API, WebSockets, limitation de débit).

## 9. Jeton des WebSockets

- Corrigé : la documentation de `_verifier_token` (`api/canal_temps_reel.py`, `api/canal_agent_applicatif.py`) disait que le jeton est dans l'URL. Il est dans le premier message JSON après l'ouverture, champ `auth_token`, jamais dans l'URL.

## 10. Messages entre la page et les iframes (frontend)

- Corrigé côté frontend : l'iframe du widget vérifie maintenant que la demande vient de la fenêtre parente, et répond à l'origine de l'émetteur quand elle est connue.
- Gardé, justifié : les écouteurs de la page parente contrôlent déjà `event.source` (l'origine d'un iframe sans `allow-same-origin` est opaque, `event.origin` n'est donc pas exploitable). Les `postMessage(..., '*')` restants sont obligatoires : une page ne peut pas cibler l'origine opaque d'un iframe, et l'iframe ne connaît pas l'origine de la page avant son premier message. Ces messages ne contiennent ni secret ni donnée personnelle (palette, hauteur, état d'animation).

## 11. Surface d'exécution et DNS rebinding

- Corrigé : `valider_url_externe` résolvait le nom, puis la requête le résolvait une seconde fois, et les redirections suivies par `requests` n'étaient pas vérifiées. Le nouveau module `core/requests_externe_sur.py` contrôle l'adresse IP réellement jointe à chaque connexion, y compris à chaque saut de redirection. Il est utilisé pour toutes les requêtes `requests` dont l'adresse vient d'un utilisateur.
- Limite connue : la capture de site par navigateur (`core/images_produits_publics.py`, Playwright) filtre chaque requête avec `valider_url_externe` mais le navigateur résout lui-même le nom. À traiter si cette fonctionnalité s'ouvre à un public plus large.

## 12. Faux secrets dans les tests

- Corrigé : les clés factices des tests ne ressemblent plus à des JWT (`cle-factice.pour-tests.sans-valeur`), pour ne plus être signalées comme des clés réelles par un scanner. La forme à trois segments est gardée car le client Supabase la vérifie. Un test (`tests/test_audit_securite_points_7_13.py`) empêche leur retour.
- Gardé : la clé `anon` de `next.config.mjs` côté frontend est une clé publique par conception (protégée par les règles RLS), pas un secret.

## 13. Code désactivé

- Gardé, justifié : `_desactive_programme/` et `_desactive_roles_hierarchie/` conservent l'ancien code par décision de Bourama (29/08/2026 et 06/09/2026), avec des fichiers d'avertissement. Rien dans l'application ne les importe.
- Corrigé : ces dossiers sont exclus de l'image de production (`.dockerignore`), donc plus de surface dormante déployée.
