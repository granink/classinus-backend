"""Plusieurs couleurs d'une présentation : fiche du contenu, fabrication au clic, réutilisation."""
import io

import pytest
from pptx import Presentation

from core import couleurs_presentation as couleurs
from core import generation_documents, generation_pptx_riche, theme_pptx

PALETTES = [
    {"fond": "FFFFFF", "texte": "111111", "principale": hexa, "accent": "E9C46A", "couverture": hexa}
    for hexa in ("1D3557", "2A9D8F", "9B2226")
]
BASE = "https://exemple.test/fichiers/r2/b/"


class StockageMemoire:
    def __init__(self):
        self.objets = {}

    def from_(self, _bucket):
        return self

    def upload(self, chemin, contenu, _options=None):
        self.objets[chemin] = contenu

    def download(self, chemin):
        return self.objets[chemin]

    def get_public_url(self, chemin):
        return BASE + chemin


@pytest.fixture
def stockage(monkeypatch):
    memoire = StockageMemoire()
    monkeypatch.setattr(couleurs, "stockage_r2", memoire)
    monkeypatch.setattr(generation_documents, "stockage_r2", memoire)
    monkeypatch.setattr(generation_documents, "conversion_disponible", lambda: False)
    monkeypatch.setattr(generation_pptx_riche, "lire_presentation", lambda url: memoire.objets[url[len(BASE):]])
    return memoire


def _generer(**plus):
    return generation_documents.generer_pptx(
        "Les océans", [{"titre": "Courants", "puces": ["a", "b"]}], couleurs=PALETTES[0],
        autres_couleurs=PALETTES, **plus)


def test_palettes_completes_sans_doublon():
    assert couleurs.palettes_valides([PALETTES[0], PALETTES[0], {"fond": "FFF"}, "x"]) == [PALETTES[0]]
    assert len(couleurs.palettes_valides(couleurs.completer_palettes([], {}, "Titre"))) == 3
    assert couleurs.completer_palettes(PALETTES) == couleurs.palettes_valides(PALETTES)


def test_fabrique_au_clic_seulement_puis_reutilise(stockage):
    url = _generer()["url"]
    assert sum(chemin.endswith(".pptx") for chemin in stockage.objets) == 1
    premier = couleurs.fabriquer(url, 1)
    second = couleurs.fabriquer(url, 1)
    assert premier["nouveau"] and not second["nouveau"] and second["url"] == premier["url"]
    assert sum(chemin.endswith(".pptx") for chemin in stockage.objets) == 2
    assert couleurs.etat(url)["palettes"][1]["url"] == premier["url"]
    fichier = Presentation(io.BytesIO(stockage.objets[premier["url"][len(BASE):]]))
    assert theme_pptx.lire_reglages(fichier)["couleurs"]["principale"] == "2A9D8F"


def test_la_suite_garde_la_couleur_et_tout_le_contenu(stockage):
    url = _generer()["url"]
    variante = couleurs.fabriquer(url, 2)["url"]
    suite = generation_documents.generer_pptx("Les océans", [{"titre": "Marées", "puces": ["c"]}],
                                              url_presentation=variante)["url"]
    fiche = couleurs.lire_fiche(suite)
    assert len(fiche["parties"]) == 2 and fiche["reglages"]["couleurs"]["principale"] == "9B2226"
    longue = stockage.objets[couleurs.fabriquer(suite, 0)["url"][len(BASE):]]
    assert len(Presentation(io.BytesIO(longue)).slides) == len(
        Presentation(io.BytesIO(stockage.objets[suite[len(BASE):]])).slides)


def test_jamais_sur_un_lien_etranger(stockage):
    assert couleurs.etat("https://ailleurs.test/a.pptx")["disponible"] is False
    with pytest.raises(couleurs.CouleursErreur):
        couleurs.fabriquer("https://ailleurs.test/a.pptx", 0)


def test_ajout_de_palettes_apres_coup(stockage):
    url = _generer()["url"]
    nouvelle = {**PALETTES[0], "principale": "6A4C93"}
    assert couleurs.ajouter_palettes(url, [nouvelle]) == 1
    assert len(couleurs.etat(url)["palettes"]) == 4


@pytest.mark.parametrize("style", ["affiche", "rapport"])
def test_les_styles_imposes_se_recolorent_sans_changer_de_style(stockage, style):
    url = _generer(langage=style)["url"]
    copie = couleurs.fabriquer(url, 1)["url"]
    reglages = theme_pptx.lire_reglages(Presentation(io.BytesIO(stockage.objets[copie[len(BASE):]])))
    assert reglages["langage"] == style and reglages["couleurs"]["principale"] == "2A9D8F"


def test_la_modification_garde_les_palettes(stockage):
    url = _generer()["url"]
    modifiee = generation_documents.generer_pptx("Les océans", [{"titre": "Vagues", "puces": ["d"]}], couleurs=PALETTES[0])
    couleurs.reporter(url, modifiee)
    assert "#couleurs-lot-" in modifiee["url"]
    assert len(couleurs.etat(modifiee["url"])["palettes"]) == 3


def test_sans_palettes_le_lien_reste_intact(stockage):
    url = generation_documents.generer_pptx("Les océans", [{"titre": "A", "puces": ["a"]}])["url"]
    resultat = {"url": url}
    couleurs.marquer(resultat)
    assert resultat["url"] == url


def test_nouvelles_palettes_redonnent_un_lien_marque(stockage):
    url = _generer()["url"]
    avant = couleurs.lien_a_redonner(url)
    couleurs.ajouter_palettes(url, [{**PALETTES[0], "principale": "6A4C93"}])
    apres = couleurs.lien_a_redonner(url)
    assert apres.startswith(f"{url}#couleurs-lot-") and apres != avant
