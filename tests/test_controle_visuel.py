"""Verifie le controle visuel des documents generes (core/controle_visuel.py) : texte qui touche le bord, page
vide, derniere page presque vide, diapositive qui deborde, garde-fous (reglage coupe, trop de pages, PDF illisible).
Les PDF de mesure sont fabriques avec PyMuPDF : aucun reseau, aucune conversion. Les tests avec un vrai Word
tournent seulement si LibreOffice est installe."""

import os
import shutil
import sys
import unittest
from unittest.mock import patch

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "core"))
for _cle, _valeur in dict(
    SUPABASE_URL="https://x.supabase.co", SUPABASE_SECRET="x", R2_ENDPOINT="https://r2.test",
    R2_ACCESS_KEY_ID="t", R2_SECRET_ACCESS_KEY="t", R2_BUCKET_NAME="t",
).items():
    os.environ.setdefault(_cle, _valeur)

# Les mesures se testent sans le regard du modèle de vision (réseau) : les tests de ce regard le rallument.
os.environ["DOCUMENTS_CONTROLE_VISION"] = "0"

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

from core import controle_visuel as cv

A4 = (595, 842)
DIAPO = (960, 540)


def faire_pdf(pages: list, taille=A4) -> bytes:
    """pages : une liste de listes de (x, y, texte). Une page sans texte reste blanche."""
    document = pymupdf.open()
    for textes in pages:
        page = document.new_page(width=taille[0], height=taille[1])
        for x, y, texte in textes:
            page.insert_text((x, y), texte, fontsize=11)
    contenu = document.tobytes()
    document.close()
    return contenu


def corps(n: int, x: float = 72, y: float = 100):
    """Un bloc de n mots bien a l'interieur de la page."""
    return [(x, y + 14 * (i // 10), " ".join(["mot"] * 10)) for i in range(max(n // 10, 1))]


class TestAnalyserPdf(unittest.TestCase):
    def test_document_normal_sans_avertissement(self):
        pdf = faire_pdf([corps(200), corps(200) + [(280, 800, "2")]])
        resultat = cv.analyser_pdf(pdf, "word")
        self.assertEqual(resultat["pages"], 2)
        self.assertEqual(resultat["avertissements"], [])

    def test_texte_qui_depasse_a_droite_est_signale(self):
        pdf = faire_pdf([corps(200), corps(200) + [(560, 300, "tableau trop large qui sort")]])
        avertissements = cv.analyser_pdf(pdf, "pdf")["avertissements"]
        self.assertEqual(len(avertissements), 1)
        self.assertIn("Page 2", avertissements[0])
        self.assertIn("bord", avertissements[0])

    def test_page_vide_avec_seulement_un_numero_est_signalee(self):
        pdf = faire_pdf([corps(200), [(290, 800, "2")], corps(200)])
        avertissements = cv.analyser_pdf(pdf, "word")["avertissements"]
        self.assertEqual(len(avertissements), 1)
        self.assertIn("Page 2", avertissements[0])
        self.assertIn("vide", avertissements[0])

    def test_derniere_page_presque_vide_est_signalee(self):
        pdf = faire_pdf([corps(300), corps(8) + [(290, 800, "2")]])
        avertissements = cv.analyser_pdf(pdf, "word")["avertissements"]
        self.assertEqual(len(avertissements), 1)
        self.assertIn("dernière page", avertissements[0])
        self.assertIn("1 page", avertissements[0])

    def test_derniere_page_correctement_remplie_est_acceptee(self):
        pdf = faire_pdf([corps(300), corps(120)])
        self.assertEqual(cv.analyser_pdf(pdf, "word")["avertissements"], [])

    def test_une_seule_page_courte_est_acceptee(self):
        self.assertEqual(cv.analyser_pdf(faire_pdf([corps(30)]), "word")["avertissements"], [])

    def test_diapositive_qui_deborde_est_signalee_avec_le_mot_diapositive(self):
        pdf = faire_pdf([corps(30), [(900, 300, "texte qui sort de la diapositive")]], taille=DIAPO)
        avertissements = cv.analyser_pdf(pdf, "powerpoint")["avertissements"]
        self.assertEqual(len(avertissements), 1)
        self.assertIn("Diapositive 2", avertissements[0])

    def test_une_presentation_ne_signale_pas_une_derniere_page_courte(self):
        pdf = faire_pdf([corps(30), corps(5)], taille=DIAPO)
        self.assertEqual(cv.analyser_pdf(pdf, "powerpoint")["avertissements"], [])

    def test_plusieurs_pages_au_bord_sont_groupees_en_une_phrase(self):
        pdf = faire_pdf([corps(100) + [(570, 300, "sort")], corps(100) + [(570, 300, "sort")]])
        avertissements = cv.analyser_pdf(pdf, "pdf")["avertissements"]
        self.assertEqual(len(avertissements), 1)
        self.assertIn("Pages 1, 2", avertissements[0])

    def test_trop_de_pages_pas_de_controle(self):
        pdf = faire_pdf([corps(100)] * 3)
        with patch.dict(os.environ, {"DOCUMENTS_CONTROLE_PAGES_MAX": "2"}):
            resultat = cv.analyser_pdf(pdf, "word")
        self.assertEqual(resultat, {"pages": 3, "avertissements": []})

    def test_pdf_illisible_ne_leve_pas_d_exception(self):
        self.assertEqual(cv.analyser_pdf(b"ceci n'est pas un pdf", "word"), {"pages": None, "avertissements": []})
        self.assertEqual(cv.analyser_pdf(b"", "word"), {"pages": None, "avertissements": []})

    def test_genre_inconnu_ignore(self):
        self.assertEqual(cv.analyser_pdf(faire_pdf([corps(30)]), "csv"), {"pages": None, "avertissements": []})

    def test_excel_cellules_en_dieses_signalees(self):
        pdf = faire_pdf([corps(30) + [(100, 300, "########")]])
        resultat = cv.analyser_pdf(pdf, "excel")
        self.assertEqual(len(resultat["avertissements"]), 1)
        self.assertIn("###", resultat["avertissements"][0])
        self.assertIn("Page imprimée 1", resultat["avertissements"][0])

    def test_excel_deux_dieses_ne_comptent_pas(self):
        self.assertEqual(cv.analyser_pdf(faire_pdf([corps(30) + [(100, 300, "##")]]), "excel")["avertissements"], [])

    def test_excel_page_normale_sans_avertissement(self):
        self.assertEqual(cv.analyser_pdf(faire_pdf([corps(30)]), "excel")["avertissements"], [])

    def test_excel_derniere_page_presque_vide_n_est_pas_un_defaut(self):
        resultat = cv.analyser_pdf(faire_pdf([corps(200), corps(5)]), "excel")
        self.assertEqual(resultat["avertissements"], [])

    def test_excel_contenu_au_bord_signale(self):
        resultat = cv.analyser_pdf(faire_pdf([corps(30) + [(2, 300, "colonne")]]), "excel")
        self.assertEqual(len(resultat["avertissements"]), 1)
        self.assertIn("bord", resultat["avertissements"][0])

    def test_reglage_actif(self):
        with patch.dict(os.environ, {"DOCUMENTS_CONTROLE_VISUEL": "0"}):
            self.assertFalse(cv.actif())
        with patch.dict(os.environ, {"DOCUMENTS_CONTROLE_VISUEL": "1"}):
            self.assertTrue(cv.actif())

    def test_les_phrases_n_ont_pas_de_tiret_double_ni_long(self):
        pdf = faire_pdf([corps(300) + [(570, 300, "sort")], [(290, 800, "2")], corps(8)])
        for phrase in cv.analyser_pdf(pdf, "word")["avertissements"]:
            self.assertNotIn("--", phrase)
            self.assertNotIn("\u2014", phrase)


@unittest.skipUnless(shutil.which("soffice") or shutil.which("libreoffice"), "LibreOffice absent")
class TestAvecUnVraiWord(unittest.TestCase):
    def setUp(self):
        from core import textes_documents

        textes_documents._cache.mettre("tout", {})
        self.addCleanup(textes_documents._cache.vider)

    def _word(self, markdown: str):
        from core.generation_word_riche import construire_document_word

        return construire_document_word("Titre", markdown, avertissements=[])

    def test_double_saut_de_page_donne_une_page_vide(self):
        mots = " ".join(["texte"] * 50)
        contenu = self._word(f"# A\n\n{mots}\n\n\\newpage\n\n\\newpage\n\n# B\n\n{mots}")
        resultat = cv.analyser_fichier(contenu, "word")
        self.assertEqual(resultat["pages"], 3)
        self.assertTrue(any("Page 2" in a and "vide" in a for a in resultat["avertissements"]))

    def test_document_normal_n_a_aucun_avertissement(self):
        mots = " ".join(["texte"] * 120)
        contenu = self._word("# A\n\n" + (mots + "\n\n") * 4)
        self.assertEqual(cv.analyser_fichier(contenu, "word")["avertissements"], [])

    def test_fichier_non_office_renvoie_none(self):
        self.assertIsNone(cv.analyser_fichier(b"x", "csv"))


class TestRegardModeleVision(unittest.TestCase):
    """Le regard du modèle de vision est simulé : aucun appel réseau."""

    def setUp(self):
        patcher = patch.dict(os.environ, {"DOCUMENTS_CONTROLE_VISION": "1"})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.pdf = faire_pdf([corps(200)])

    def test_pages_montrees(self):
        self.assertEqual(cv._pages_a_montrer(5, 12), [1, 2, 3, 4, 5])
        repartition = cv._pages_a_montrer(100, 12)
        self.assertEqual((len(repartition), repartition[0], repartition[-1]), (12, 1, 100))

    def test_reponse_lue_avec_prudence(self):
        self.assertEqual(cv._lire_remarques('[{"page": 2, "probleme": "texte coupé"}]', {1, 2}), [(2, "texte coupé")])
        self.assertEqual(cv._lire_remarques('[{"page": 9, "probleme": "x"}]', {1, 2}), [])
        self.assertEqual(cv._lire_remarques("pas du json", {1}), [])
        self.assertEqual(cv._lire_remarques("[]", {1}), [])
        self.assertEqual(cv._lire_remarques("", {1}), [])

    def test_remarques_ajoutees_aux_avertissements(self):
        with patch.object(cv, "_regarder_lot", return_value='[{"page": 1, "probleme": "titre illisible"}]'):
            avertissements = cv.analyser_pdf(self.pdf, "pdf")["avertissements"]
        self.assertTrue(any("Page 1 : titre illisible" in a for a in avertissements))

    def test_diapositive_nommee_diapositive(self):
        with patch.object(cv, "_regarder_lot", return_value='[{"page": 1, "probleme": "image coupée"}]'):
            avertissements = cv.analyser_pdf(self.pdf, "powerpoint")["avertissements"]
        self.assertTrue(any("Diapositive 1 : image coupée" in a for a in avertissements))

    def test_une_panne_ne_fait_jamais_echouer(self):
        with patch.object(cv, "_regarder_lot", side_effect=RuntimeError("panne")):
            self.assertEqual(cv.analyser_pdf(self.pdf, "pdf")["avertissements"], [])

    def test_reglage_qui_coupe_le_regard(self):
        with patch.dict(os.environ, {"DOCUMENTS_CONTROLE_VISION": "0"}), \
                patch.object(cv, "_regarder_lot", side_effect=AssertionError("ne doit pas être appelé")):
            self.assertEqual(cv.analyser_pdf(self.pdf, "pdf")["avertissements"], [])


if __name__ == "__main__":
    unittest.main()

