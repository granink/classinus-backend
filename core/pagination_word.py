"""Pagination réelle d'un document Word : texte de chaque page, d'après une conversion PDF locale (LibreOffice).

Sert à écrire les numéros de page du sommaire (core/generation_word_riche.py, renseigner_numeros_sommaire).
Conversion locale et non CloudConvert : le quota d'aperçu (CloudConvert) ne doit pas être consommé deux fois
par document. Même garde-fous que core/conversion_office.py : une seule conversion à la fois, durée et
mémoire limitées, et on renvoie None au moindre problème (le document reste valide, numéros vides).
"""
import io
import logging
import os
import shutil
import subprocess
import tempfile
import threading

from core.conversion_office import DUREE_MAX_SECONDES, _executable, _limiter_ressources

_verrou = threading.Semaphore(1)
ATTENTE_MAX_SECONDES = 30


def pages_du_document(contenu_docx: bytes):
    """Liste du texte de chaque page, ou None si la conversion n'est pas possible."""
    executable = _executable()
    if executable is None or not _verrou.acquire(timeout=ATTENTE_MAX_SECONDES):
        return None
    dossier = tempfile.mkdtemp(prefix="pagination-word-")
    try:
        entree = os.path.join(dossier, "entree.docx")
        with open(entree, "wb") as f:
            f.write(contenu_docx)
        resultat = subprocess.run(
            [executable, "--headless", "--norestore", "--nolockcheck", "--nodefault", "--nofirststartwizard",
             f"-env:UserInstallation=file://{dossier}/profil", "--convert-to", "pdf",
             "--outdir", dossier, entree],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=DUREE_MAX_SECONDES,
            env={**os.environ, "HOME": dossier}, preexec_fn=_limiter_ressources,
        )
        sortie = os.path.join(dossier, "entree.pdf")
        if resultat.returncode != 0 or not os.path.exists(sortie):
            logging.warning("Pagination Word : échec de la conversion (code %s).", resultat.returncode)
            return None
        from PyPDF2 import PdfReader

        with open(sortie, "rb") as f:
            return [(page.extract_text() or "") for page in PdfReader(io.BytesIO(f.read())).pages]
    except Exception as e:
        logging.warning("Pagination Word impossible : %s", e)
        return None
    finally:
        shutil.rmtree(dossier, ignore_errors=True)
        _verrou.release()
