"""PowerPoint : les dessins SVG du modèle sont nettoyés, placés en image vectorielle, avec une copie PNG."""
import io
import zipfile

import pytest

import conftest  # noqa: F401
from core import dessin_svg_pptx
from core.generation_pptx_riche import construire_presentation

SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 540"><rect width="1200" height="540" fill="#eef"/>'
       '<text x="40" y="80" font-size="30">Évaporation</text></svg>')


def _chromium_present() -> bool:
    rendu = dessin_svg_pptx.rendre({dessin_svg_pptx.cle(SVG): SVG})
    return "png" in rendu[dessin_svg_pptx.cle(SVG)]


def test_nettoyage_retire_scripts_et_ressources_exterieures():
    sale = SVG.replace("</svg>", '<script>alert(1)</script><image href="http://exemple.org/a.png"/>'
                       '<rect onclick="x()" fill="url(http://exemple.org/b)"/></svg>')
    propre = dessin_svg_pptx.nettoyer(sale)[0]
    for interdit in ("script", "exemple.org", "onclick"):
        assert interdit not in propre


@pytest.mark.parametrize("source", ["pas du svg", "<html/>", '<!DOCTYPE svg><svg/>',
                                    '<svg xmlns="http://www.w3.org/2000/svg"/>'])
def test_dessin_illisible_refuse(source):
    with pytest.raises(ValueError):
        dessin_svg_pptx.nettoyer(source)


def test_dessin_illisible_signale_sans_perdre_la_presentation():
    octets, avertissements = construire_presentation("Essai", [{"titre": "T", "puces": ["a"], "svg": "<svg"}])
    assert octets and any("SVG" in a for a in avertissements)


@pytest.mark.skipif(not _chromium_present(), reason="Chromium absent")
def test_dessin_place_en_svg_avec_copie_png():
    chevauche = SVG.replace("</svg>", '<text x="42" y="82" font-size="30">Condensation</text></svg>')
    octets, avertissements = construire_presentation(
        "Essai", [{"titre": "Cycle", "svg": SVG}, {"titre": "Suite", "svg": chevauche}])
    noms = zipfile.ZipFile(io.BytesIO(octets)).namelist()
    assert len([n for n in noms if n.endswith(".svg")]) == 2
    assert any(n.endswith(".png") for n in noms)
    xml = zipfile.ZipFile(io.BytesIO(octets)).read("ppt/slides/slide2.xml").decode()
    assert "svgBlip" in xml
    assert any("chevauchent" in a for a in avertissements)
