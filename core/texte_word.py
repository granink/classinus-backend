"""Lecture d'un document Word dans sa version finale.

Un Word corrigé avec le suivi des modifications range le texte ajouté dans w:ins, que python-docx ne lit pas :
sans ce passage, le modèle recevait un texte avec des trous. Réservé à la LECTURE : ne jamais enregistrer le
document rendu ici, les corrections de la personne y sont acceptées.
"""
import io

from docx import Document
from docx.oxml.ns import qn

# Contenu présent dans la version finale : on retire l'enveloppe et on garde ce qu'elle contient.
_A_GARDER = (qn("w:ins"), qn("w:moveTo"))
# Contenu supprimé, ou parti ailleurs : on l'enlève.
_A_ENLEVER = (qn("w:del"), qn("w:moveFrom"))


def ouvrir_version_finale(contenu: bytes):
    """Document python-docx avec les corrections appliquées, en mémoire seulement."""
    document = Document(io.BytesIO(contenu))
    corps = document.element.body
    for element in list(corps.iter(*_A_ENLEVER)):
        element.getparent().remove(element)
    for element in list(corps.iter(*_A_GARDER)):
        parent = element.getparent()
        for enfant in list(element):
            element.addprevious(enfant)
        parent.remove(element)
    return document
