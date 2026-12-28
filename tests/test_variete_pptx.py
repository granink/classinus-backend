"""Variété entre les pages : les listes courtes changent de forme d'une page à la suivante, sans perdre de texte."""
import io
import unittest

from pptx import Presentation

from core.generation_pptx_riche import construire_presentation

PUCES = ["Premier point", "Deuxième point", "Troisième point", "Quatrième point"]


def _pages(langage="moderne", **extra):
    diapos = [{"titre": f"Page {i}", "puces": PUCES, **extra} for i in range(3)]
    octets, _ = construire_presentation("Essai", diapos, langage=langage)
    return list(Presentation(io.BytesIO(octets)).slides)[1:]


def _boites(diapositive):
    """Nombre de zones de texte contenant une puce demandée."""
    return sum(1 for f in diapositive.shapes if f.has_text_frame and any(p in f.text_frame.text for p in PUCES))


class VarieteTest(unittest.TestCase):
    def test_les_formes_changent_sans_perdre_de_texte(self):
        pages = _pages()
        self.assertEqual(sorted(_boites(p) for p in pages), [1, 4, 4])
        dispositions = set()
        for page in pages:
            textes = "\n".join(f.text_frame.text for f in page.shapes if f.has_text_frame)
            for puce in PUCES:
                self.assertIn(puce, textes)
            dispositions.add(tuple((f.left, f.top) for f in page.shapes if f.has_text_frame and PUCES[1] in f.text_frame.text))
        self.assertEqual(len(dispositions), 3)

    def test_classique_reste_identique(self):
        self.assertEqual([_boites(p) for p in _pages("classique")], [1, 1, 1])

    def test_une_animation_garde_la_liste(self):
        self.assertEqual([_boites(p) for p in _pages(animation="puces")], [1, 1, 1])


if __name__ == "__main__":
    unittest.main()


def test_phrase_seule_sans_puce_et_au_milieu():
    import io

    from pptx import Presentation

    from core.generation_pptx_riche import construire_presentation

    for langage in ("magazine", "affiche", "rapport"):
        octets, _ = construire_presentation(
            "Bilan", [{"titre": "Croissance", "contenu": "- Le chiffre d'affaires passe de 60 à 92 kTND."}],
            langage=langage)
        page = list(Presentation(io.BytesIO(octets)).slides)[-1]
        boite = next(f for f in page.shapes if f.has_text_frame and "chiffre d'affaires" in f.text_frame.text)
        assert "buChar" not in boite._element.xml, langage
        assert 2.5 < (boite.top + boite.height / 2) / 914400 < 5.5, langage
