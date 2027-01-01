"""Recherche des longs documents : c'est le modèle choisi qui appelle les outils."""
import json
import unittest
from types import SimpleNamespace as O
from unittest import mock

from core import document_long_sources as sources


def _morceau(texte=None, outil=None):
    appels = None
    if outil:
        appels = [O(index=0, id="a1", function=O(name=outil[0], arguments=json.dumps({"requete": outil[1]})))]
    return O(usage=None, choices=[O(finish_reason=None, delta=O(content=texte, tool_calls=appels))])


class _Client:
    def __init__(self, tours):
        self.tours, self.demandes = list(tours), []
        self.chat = O(completions=O(create=self._creer))

    def _creer(self, **arguments):
        self.demandes.append(arguments)
        return iter(self.tours.pop(0))


def _etat():
    return {"id": "x", "format": "word", "modele": "mon-modele", "brief": "", "source": "", "chapitres": []}


class Sources(unittest.TestCase):
    def test_le_modele_choisi_appelle_les_outils_puis_ecrit(self):
        page = {"titre": "Loi", "url": "https://ex.org/loi", "extrait": "SUARL"}
        client = _Client([[_morceau(outil=(sources._OUTIL_WEB, "statuts Tunisie"))], [_morceau("Le chapitre.")]])
        ecrire, chapitre = mock.Mock(), {"texte": ""}
        with mock.patch.object(sources, "_client", return_value=client), \
                mock.patch.object(sources, "_chercher_web", return_value=[page]) as chercher:
            texte = sources.ecrire_chapitre(_etat(), chapitre, ecrire, "systeme", "consigne")
        self.assertEqual(texte, "Le chapitre.")
        chercher.assert_called_once_with("statuts Tunisie")
        ecrire.assert_not_called()
        self.assertEqual({d["model"] for d in client.demandes}, {"mon-modele"})
        self.assertIn("ex.org/loi", client.demandes[1]["messages"][-1]["content"])

    def test_modele_sans_outils_decide_lui_meme(self):
        ecrire = mock.Mock(side_effect=['{"web": ["statuts"], "images": []}', "Le chapitre."])
        page = {"titre": "Loi", "url": "https://ex.org/loi", "extrait": "SUARL"}
        with mock.patch.object(sources, "_client", return_value=None), \
                mock.patch.object(sources, "_chercher_web", return_value=[page]):
            texte = sources.ecrire_chapitre(_etat(), {"texte": ""}, ecrire, "systeme", "consigne")
        self.assertEqual(texte, "Le chapitre.")
        self.assertEqual({a.kwargs["modele"] for a in ecrire.call_args_list}, {"mon-modele"})
        self.assertIn("ex.org/loi", ecrire.call_args_list[1].args[1])

    def test_images_inventees_retirees(self):
        chapitre = {"sources": {"web": [], "images": [{"url": "https://ex.org/a.jpg", "titre": "a"}]}}
        rendu = sources.sans_images_inventees("![a](https://ex.org/a.jpg) ![b](https://faux.org/b.jpg)", _etat(), chapitre)
        self.assertIn("ex.org/a.jpg", rendu)
        self.assertNotIn("faux.org", rendu)


if __name__ == "__main__":
    unittest.main()
