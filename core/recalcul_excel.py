"""
Recalcule une copie d'un classeur avec LibreOffice pour vérifier ses formules (13/12/2026).

openpyxl écrit les formules sans les calculer. LibreOffice, lancé comme dans core/conversion_office.py
(processus séparé, dossier à lui, limites de durée et de mémoire) mais avec un environnement vidé des
secrets du serveur, produit une copie calculée qui n'est lue que pour ce contrôle.
"""

import io
import logging
import os
import subprocess
import tempfile
import threading

from openpyxl import load_workbook

from core.conversion_office import _executable, _limiter_ressources

DUREE_MAX_SECONDES = 45
TAILLE_MAX_OCTETS = 5 * 1024 * 1024
ERREURS_MAX = 10
VALEURS_MAX = 20

# Une seule à la fois : LibreOffice prend beaucoup de mémoire.
_place = threading.Lock()


def verifier_formules(contenu: bytes) -> dict:
    """
    Renvoie {"verifie": bool, "erreurs": ["Feuille!B4 : #DIV/0! (formule)"], "valeurs": ["Feuille!B9 = 42"]}.
    verifie=False quand le contrôle n'a pas pu avoir lieu. Ne lève jamais d'exception.
    """
    non_verifie = {"verifie": False, "erreurs": [], "valeurs": []}
    try:
        source = load_workbook(io.BytesIO(contenu))
        formules = [
            (feuille.title, c.coordinate, c.value)
            for feuille in source.worksheets
            for ligne in feuille.iter_rows()
            for c in ligne
            if c.data_type == "f"
        ]
        if not formules:
            return {"verifie": True, "erreurs": [], "valeurs": []}
        executable = _executable()
        if executable is None or len(contenu) > TAILLE_MAX_OCTETS:
            return non_verifie
        with _place, tempfile.TemporaryDirectory(prefix="recalcul-") as dossier:
            entree = os.path.join(dossier, "entree.xlsx")
            sortie = os.path.join(dossier, "sortie")
            os.makedirs(sortie)
            with open(entree, "wb") as f:
                f.write(contenu)
            subprocess.run(
                [executable, "--headless", "--norestore", "--nolockcheck", "--nodefault", "--nofirststartwizard",
                 f"-env:UserInstallation=file://{dossier}/profil",
                 "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", sortie, entree],
                env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": dossier},
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=DUREE_MAX_SECONDES,
                preexec_fn=_limiter_ressources,
                check=True,
            )
            calcule = load_workbook(os.path.join(sortie, "entree.xlsx"), data_only=True)
            erreurs, valeurs = [], []
            for nom, adresse, formule in formules:
                valeur = calcule[nom][adresse].value
                if isinstance(valeur, str) and (valeur.startswith("#") or valeur.startswith("Err:")):
                    erreurs.append(f"{nom}!{adresse} : {valeur} (formule {formule})")
                elif valeur is not None:
                    valeurs.append(f"{nom}!{adresse} = {round(valeur, 4) if isinstance(valeur, float) else valeur}")
        # Les dernières formules (totaux, synthèses) sont les plus utiles à relire.
        return {"verifie": True, "erreurs": erreurs[:ERREURS_MAX], "valeurs": valeurs[-VALEURS_MAX:]}
    except Exception as e:
        logging.warning("Recalcul du classeur impossible : %s", e)
        return non_verifie
