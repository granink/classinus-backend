"""Style « affiche » et styles imposés aux versions d'une présentation."""
import io

from pptx import Presentation

from core import langages_pptx, styles_imposes_pptx
from core.generation_pptx_riche import construire_presentation

DIAPOS = [
    {"titre": "Raisons", "colonnes": [{"titre": "Coût", "contenu": "En hausse"}, {"titre": "Usage", "contenu": "Saisonnier"}]},
    {"titre": "Chiffres", "chiffres": [{"valeur": "38 %", "libelle": "a"}, {"valeur": "1 200", "libelle": "b"}]},
    {"titre": "Cycle", "animation": "etapes", "schema": {"type": "cycle", "etapes": ["un", "deux", "trois"]}},
]


def _construire(**options):
    octets, avertissements = construire_presentation("Bilan", DIAPOS, "Sous", {"principale": "3F5512"}, **options)
    return Presentation(io.BytesIO(octets)), avertissements


def test_affiche_sans_carte_et_chiffre_dominant():
    presentation, avertissements = _construire(langage="affiche")
    assert not avertissements
    formes = [f for d in presentation.slides for f in d.shapes]
    assert not [f for f in formes if f.name.startswith("Rounded Rectangle")]
    tailles = [f.text_frame.paragraphs[0].runs[0].font.size.pt for f in presentation.slides[2].shapes
               if f.has_text_frame and f.text.startswith(("38", "1\u00a0200"))]
    assert tailles[0] > 2 * tailles[1]
    assert len([f for f in presentation.slides[3].shapes if f.name.startswith("classinus_schema_etape_")]) == 3


def test_la_suite_garde_le_style():
    octets, _ = construire_presentation("Bilan", DIAPOS, langage="affiche")
    suite, _ = construire_presentation("Bilan", [{"titre": "Suite", "puces": ["a", "b"]}], base=octets)
    derniere = Presentation(io.BytesIO(suite)).slides[-1]
    assert [f.text for f in derniere.shapes if f.has_text_frame][1:3] == ["1", "a"]


def test_versions_imposees(monkeypatch):
    monkeypatch.setattr(styles_imposes_pptx, "disponibles", lambda: ("affiche", "rapport"))
    styles = [{"couleurs": {"principale": "111111"}, "langage": "epure"}, {"couleurs": {"principale": "222222"}}]
    faites = styles_imposes_pptx.versions(styles, "moderne", langages_pptx.NOMS, 2)
    assert [v["langage"] for v in faites] == ["affiche", "rapport"]
    assert faites[0]["couleurs"] == styles[0]["couleurs"]


def test_sans_module_rapport_la_rotation_complete(monkeypatch):
    monkeypatch.setattr(styles_imposes_pptx, "disponibles", lambda: ("affiche",))
    faites = styles_imposes_pptx.versions([{"couleurs": {}}, {"couleurs": {}}], "moderne", langages_pptx.NOMS, 2)
    assert faites[0]["langage"] == "affiche" and faites[1]["langage"] in langages_pptx.NOMS


def test_la_premiere_version_reste_un_des_huit():
    assert styles_imposes_pptx.premier("affiche") == ""
    assert styles_imposes_pptx.premier("epure") == "epure"


def test_la_chaine_fabrique_affiche_en_deuxieme(monkeypatch):
    from core import generation_documents

    monkeypatch.setattr(generation_documents, "_uploader_avec_apercu",
                        lambda c, *a, **k: {"url": "u", "url_apercu": None, "avertissements": []})
    autres = [{"couleurs": {"principale": "8B1E3F"}}, {"couleurs": {"principale": "1E3A8B"}}]
    resultat = generation_documents.generer_pptx("Bilan", DIAPOS, couleurs={"principale": "3F5512"},
                                                 langage="affiche", autres_versions=autres)
    faits = [v["reglages"]["langage"] for v in resultat["versions"]]
    assert faits[0] == "affiche" and len(faits) == 2


def test_le_pourcentage_domine_meme_s_il_n_est_pas_premier():
    chiffres = [{"valeur": "1 200", "libelle": "b"}, {"valeur": "38 %", "libelle": "a"}]
    octets, _ = construire_presentation("Bilan", [{"titre": "C", "chiffres": chiffres}], langage="affiche")
    tailles = {f.text: f.text_frame.paragraphs[0].runs[0].font.size.pt
               for f in Presentation(io.BytesIO(octets)).slides[1].shapes if f.has_text_frame and f.text}
    assert tailles["38\u00a0%"] > 2 * tailles["1\u00a0200"]
