# Tests du backend

Tous les tests sont dans ce dossier. Pour tout lancer, comme le fait le CI :

    python scripts/lancer_tests.py

Pour un seul test :

    PYTHONPATH=. python -m pytest -q tests/test_xxx.py

Si le test fait `import boucle_agent` (module de `core/`), il est listé dans
`avec_core.txt` : ajouter `:core` au `PYTHONPATH`.

Pourquoi un processus par fichier : certains tests modifient des modules
globaux ou chargent un module sous deux noms (`core.x` et `x`). Lancés tous
ensemble dans un seul processus, ils se perturbent.

Fichiers de réglage :

- `avec_core.txt` : tests qui ont besoin de `core/` sur le chemin Python.
- `echecs_connus.txt` : tests déjà en échec avant le CI complet. Ils sont
  affichés sans bloquer. Quand l'un est corrigé, le lanceur le signale : le
  retirer de la liste.
- `conftest.py` : chemin racine et variables Supabase factices.

Un nouveau test doit retrouver la racine du dépôt avec
`os.path.dirname(os.path.dirname(os.path.abspath(__file__)))`, car il est
dans `tests/`.
