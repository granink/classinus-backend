"""Analyse des modèles Word, PowerPoint et Excel fournis (core/analyse_modele.py), 21/12/2026."""
import io
import os
import sys
import zipfile

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

import docx  # noqa: E402
import openpyxl  # noqa: E402
import pptx  # noqa: E402
import pytest  # noqa: E402

from core.analyse_modele import ErreurModeleUtilisateur, analyser, format_depuis_nom  # noqa: E402


def _word(modele: bool = False) -> bytes:
    document = docx.Document()
    document.add_heading("Titre", level=1)
    document.sections[0].header.paragraphs[0].text = "Charte de l'école"
    document.sections[0].different_first_page_header_footer = True
    sortie = io.BytesIO()
    document.save(sortie)
    octets = sortie.getvalue()
    return _en_modele(octets, "wordprocessingml.document.main+xml", "wordprocessingml.template.main+xml") if modele else octets


def _en_modele(octets: bytes, ancien: str, nouveau: str) -> bytes:
    entree = zipfile.ZipFile(io.BytesIO(octets))
    sortie = io.BytesIO()
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as ecrit:
        for partie in entree.infolist():
            donnees = entree.read(partie.filename)
            if partie.filename == "[Content_Types].xml":
                donnees = donnees.decode().replace(ancien, nouveau).encode()
            ecrit.writestr(partie, donnees)
    return sortie.getvalue()


def _powerpoint() -> bytes:
    sortie = io.BytesIO()
    pptx.Presentation().save(sortie)
    return sortie.getvalue()


def _excel(modele: bool = False) -> bytes:
    classeur = openpyxl.Workbook()
    feuille = classeur.active
    feuille.title = "Produits"
    feuille.append(["Nom", "Prix"])
    feuille.append(["Stylo", 1.5])
    feuille["B2"].number_format = "0.00 €"
    feuille.freeze_panes = "A2"
    feuille.auto_filter.ref = "A1:B2"
    sortie = io.BytesIO()
    classeur.save(sortie)
    octets = sortie.getvalue()
    return _en_modele(octets, "spreadsheetml.sheet.main+xml", "spreadsheetml.template.main+xml") if modele else octets


def test_format_depuis_le_nom():
    assert format_depuis_nom("charte.DOCX") == "word"
    assert format_depuis_nom("a.potx") == "powerpoint"
    assert format_depuis_nom("a.xltx") == "excel"
    assert format_depuis_nom("a.doc") is None
    assert format_depuis_nom("sans_extension") is None


@pytest.mark.parametrize("modele", [False, True])
def test_word_analyse_styles_page_et_entete(modele):
    resultat = analyser("word", _word(modele))
    assert resultat["format"] == "word" and resultat["version"] == 1
    assert any(s["nom"].lower().startswith("heading") for s in resultat["styles"])
    assert resultat["page"]["orientation"] == "portrait"
    assert resultat["en_tete"]["texte"] == "Charte de l'école"
    assert resultat["page_de_garde"] is True
    assert resultat["avertissements"] == []


def test_powerpoint_liste_les_mises_en_page():
    resultat = analyser("powerpoint", _powerpoint())
    assert resultat["mises_en_page"] and any(m["avec_titre"] for m in resultat["mises_en_page"])
    assert resultat["format_diapositive"]["largeur_cm"] > 0


@pytest.mark.parametrize("modele", [False, True])
def test_excel_analyse_feuilles_formats_et_filtre(modele):
    resultat = analyser("excel", _excel(modele))
    feuille = resultat["feuilles"][0]
    assert feuille["nom"] == "Produits" and feuille["volet_fige"] and feuille["filtre_auto"]
    assert "0.00 €" in feuille["formats_nombres"]
    assert feuille["entetes"][0]["texte"] == "Nom"


def test_fichier_vide_et_non_office_sont_refuses():
    with pytest.raises(ErreurModeleUtilisateur) as e:
        analyser("word", b"")
    assert e.value.code == "FICHIER_VIDE"
    with pytest.raises(ErreurModeleUtilisateur) as e:
        analyser("word", b"ceci n'est pas un zip")
    assert e.value.code == "MODELE_FICHIER_ILLISIBLE"


def test_un_zip_qui_n_est_pas_office_est_refuse():
    sortie = io.BytesIO()
    with zipfile.ZipFile(sortie, "w") as z:
        z.writestr("lisez-moi.txt", "bonjour")
    with pytest.raises(ErreurModeleUtilisateur) as e:
        analyser("excel", sortie.getvalue())
    assert e.value.code == "MODELE_FICHIER_ILLISIBLE"


def test_extension_et_contenu_incoherents_disent_le_vrai_format():
    with pytest.raises(ErreurModeleUtilisateur) as e:
        analyser("word", _excel())
    assert e.value.code == "MODELE_FORMAT_INCOHERENT"
    assert e.value.params == {"attendu": "word", "trouve": "excel"}


def test_archive_trop_compressee_est_refusee_par_securite():
    sortie = io.BytesIO()
    with zipfile.ZipFile(sortie, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", "0" * 5_000_000)
    with pytest.raises(ErreurModeleUtilisateur) as e:
        analyser("word", sortie.getvalue())
    assert e.value.code == "MODELE_FICHIER_SUSPECT"


def test_powerpoint_sans_zone_de_titre_est_refuse(monkeypatch):
    from core import analyse_modele, theme_pptx

    def refuse(octets):
        raise theme_pptx.ErreurModele("pas de titre")

    monkeypatch.setattr(theme_pptx, "ouvrir_modele", refuse)
    with pytest.raises(ErreurModeleUtilisateur) as e:
        analyse_modele.analyser("powerpoint", _powerpoint())
    assert e.value.code == "MODELE_POWERPOINT_SANS_TITRE"
