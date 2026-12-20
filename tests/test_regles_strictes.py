"""Les règles strictes du dépôt (scripts/verifier_regles.py) doivent toutes être respectées.

Ce test échoue dès qu'une erreur est avalée en silence, qu'un appel bloquant
se trouve dans une fonction async, qu'un print() traîne dans le code de
l'application, que les tirets doubles ou longs augmentent, ou qu'un fichier
dépasse la limite de lignes. Ne jamais l'assouplir pour faire passer le CI :
on corrige le code.
"""
import importlib.util
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def _charger():
    spec = importlib.util.spec_from_file_location("verifier_regles", RACINE / "scripts" / "verifier_regles.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_regles_strictes_respectees(capsys):
    module = _charger()
    ancien = sys.argv
    sys.argv = ["verifier_regles.py"]
    try:
        code = module.main()
    finally:
        sys.argv = ancien
    sortie = capsys.readouterr().out
    assert code == 0, sortie
