import io

from pptx import Presentation
from pptx.util import Pt

from core.chiffres_pptx import couper_unite
from core.generation_pptx_riche import construire_presentation


def test_unite_separee_du_nombre():
    assert couper_unite("9 500 TND") == ("9 500", " TND")
    assert couper_unite("12%") == ("12", " %")
    assert couper_unite("18 mois") == ("18", " mois")
    for entiere in ("40", "24h/24", "1er", "9 500 à 12 000 TND", "Zéro"):
        assert couper_unite(entiere) == (entiere, "")


def test_une_seule_taille_et_libelle_sous_la_valeur():
    chiffres = [{"valeur": "9 500 TND", "libelle": "Budget"}, {"valeur": "3", "libelle": "Quartiers"},
                {"valeur": "1 250 000 TND", "libelle": "Marché"}]
    octets, _ = construire_presentation("T", [{"titre": "N", "chiffres": chiffres}])
    cartes = {}
    for diapo in Presentation(io.BytesIO(octets)).slides:
        for forme in diapo.shapes:
            if forme.has_text_frame and len(forme.text_frame.paragraphs) == 2:
                valeur, libelle = forme.text_frame.paragraphs
                cartes[libelle.text] = (valeur, forme.top)
    assert set(cartes) == {"Budget", "Quartiers", "Marché"}
    assert len({v.runs[0].font.size for v, _ in cartes.values()}) == 1
    assert len({haut for _, haut in cartes.values()}) == 1
    budget = cartes["Budget"][0]
    assert budget.text == "9 500 TND"
    assert Pt(18) <= budget.runs[1].font.size < budget.runs[0].font.size


def test_un_seul_chiffre_en_grand_au_milieu():
    import io

    from pptx import Presentation

    from core.generation_pptx_riche import construire_presentation

    for langage in ("rapport", "affiche"):
        octets, _ = construire_presentation(
            "Bilan", [{"titre": "Cap", "chiffres": [{"valeur": "304 000 TND", "libelle": "Total estimé"}]}],
            langage=langage)
        page = list(Presentation(io.BytesIO(octets)).slides)[-1]
        boite = next(f for f in page.shapes if f.has_text_frame and "Total estimé" in f.text_frame.text)
        assert 2.5 < (boite.top + boite.height / 2) / 914400 < 5.5, langage
        assert boite.text_frame.paragraphs[0].runs[0].font.size.pt >= 90, langage
