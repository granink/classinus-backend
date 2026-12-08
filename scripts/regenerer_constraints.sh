#!/bin/sh
# Régénère constraints.txt : versions exactes résolues à partir de requirements.txt.
# À lancer volontairement, jamais automatiquement : un build ne doit pas changer de versions seul.
set -e
cd "$(dirname "$0")/.."
python -m pip install --dry-run --ignore-installed -q --report /tmp/rapport_pip.json -r requirements.txt
python - <<'PY'
import json
r = json.load(open('/tmp/rapport_pip.json'))
lignes = sorted({f"{i['metadata']['name'].lower()}=={i['metadata']['version']}" for i in r['install']})
entete = [
    "# Versions exactes résolues depuis requirements.txt (régénéré par scripts/regenerer_constraints.sh).",
    "# Utilisé par le Dockerfile : pip install -r requirements.txt -c constraints.txt.",
    "# Railpack (production Railway) lit requirements.txt seul.",
]
open('constraints.txt', 'w').write("\n".join(entete + lignes) + "\n")
PY
