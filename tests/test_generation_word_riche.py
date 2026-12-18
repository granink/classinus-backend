"""Verifie le generateur Word (12/12/2026) : couleurs, formules LaTeX converties en equations Word,
images (telechargement simule), page de garde, sommaire, sauts de page, alignements, souligne et barre, suite
d'un document en plusieurs appels, et comportement de l'outil MCP (partie intermediaire, lien de suite refuse).
Sans appel reseau : faux telechargement d'image, faux stockage.
"""

import io
import os
import re
import sys
import unittest
import zipfile
from unittest.mock import MagicMock, patch

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "core"))
os.environ.setdefault("SUPABASE_URL", "https://x.supabase.co")
os.environ.setdefault("SUPABASE_SECRET", "x")
os.environ.setdefault("R2_ENDPOINT", "https://r2.test")
os.environ.setdefault("R2_ACCESS_KEY_ID", "t")
os.environ.setdefault("R2_SECRET_ACCESS_KEY", "t")
os.environ.setdefault("R2_BUCKET_NAME", "t")

import docx as docx_lib
from docx.oxml.ns import qn
from PIL import Image

from core import generation_word_riche as g


def setUpModule():
    """Aucun test ne lit Supabase : la table de textes est posée vide, donc les replis du code servent."""
    from core import textes_documents

    textes_documents._cache.mettre("tout", {})


def tearDownModule():
    from core import textes_documents

    textes_documents._cache.vider()


def _png(largeur=200, hauteur=100) -> bytes:
    tampon = io.BytesIO()
    Image.new("RGB", (largeur, hauteur), "#E3B341").save(tampon, "PNG")
    return tampon.getvalue()


def _xml(octets: bytes, partie: str = "word/document.xml") -> str:
    return zipfile.ZipFile(io.BytesIO(octets)).read(partie).decode("utf-8")


def _textes(octets: bytes) -> list:
    return [p.text for p in docx_lib.Document(io.BytesIO(octets)).paragraphs]


class TestCouleurs(unittest.TestCase):
    def test_les_couleurs_choisies_sont_appliquees(self):
        octets = g.construire_document_word(
            "T", "# A\n\n[lien](https://x.test)\n\n| a | b |\n|---|---|\n| 1 | 2 |",
            couleurs={"principale": "#0b5c7a", "accent": "14A0A8"}, police_titres="Georgia",
        )
        titre1 = re.search(r'w:styleId="Heading1".*?</w:style>', _xml(octets, "word/styles.xml"), re.S).group(0)
        self.assertIn("0B5C7A", titre1)
        self.assertIn("Georgia", titre1)
        self.assertNotIn("majorHAnsi", titre1)
        corps = _xml(octets)
        self.assertIn('w:val="0B5C7A"', corps)
        self.assertIn(g._eclaircir("14A0A8", 0.85), corps)

    def test_aucune_couleur_imposee_et_texte_toujours_lisible(self):
        a = _xml(g.construire_document_word("Les océans", "# A"), "word/styles.xml")
        b = _xml(g.construire_document_word("La forêt", "# A"), "word/styles.xml")
        self.assertNotEqual(a, b)
        styles = _xml(g.construire_document_word("T", "# A", couleurs={"principale": "FFFF00"}), "word/styles.xml")
        titre1 = re.search(r'w:styleId="Heading1".*?</w:style>', styles, re.S).group(0)
        self.assertNotIn("FFFF00", titre1)

    def test_couleur_invalide_donne_un_avertissement(self):
        avertissements = []
        g.construire_document_word("T", "x", couleurs={"principale": "rouge"}, avertissements=avertissements)
        self.assertIn("rouge", " ".join(avertissements))

    def test_les_couleurs_ne_se_melangent_pas_entre_deux_documents(self):
        g.construire_document_word("T", "# A", couleurs={"principale": "AA0000"})
        styles = _xml(g.construire_document_word("T", "# A", couleurs={"principale": "0B5C7A"}), "word/styles.xml")
        self.assertNotIn("AA0000", styles)


class TestFormules(unittest.TestCase):
    def test_formule_en_ligne_devient_une_equation_word(self):
        corps = _xml(g.construire_document_word("T", r"Soit $E = mc^2$ ici."))
        self.assertIn("<m:oMath>", corps)
        self.assertNotIn("mc^2", corps)

    def test_formule_affichee_sur_une_ligne_et_sur_plusieurs_lignes(self):
        corps = _xml(g.construire_document_word("T", "$$\\frac{1}{2}$$\n\n$$\n\\sum_{i=1}^{n} i\n$$\n"))
        self.assertEqual(corps.count("<m:oMathPara>"), 2)
        self.assertNotIn("\\frac", corps)
        self.assertIn("m:nary", corps)

    def test_parentheses_latex(self):
        corps = _xml(g.construire_document_word("T", r"Soit \(x^2\) puis \[ y^2 \]."))
        self.assertIn("<m:oMath>", corps)

    def test_les_prix_en_dollars_ne_sont_pas_des_formules(self):
        octets = g.construire_document_word("T", "Cela coute 5$ puis 10$ au total, et $5-$10 aussi.")
        self.assertNotIn("<m:oMath>", _xml(octets))
        self.assertIn("5$ puis 10$", " ".join(_textes(octets)))

    def test_pas_de_boite_inutile_et_racine_avec_indice(self):
        corps = _xml(g.construire_document_word("T", r"$$\sqrt{x}$$"))
        self.assertNotIn("<m:box>", corps)
        racine = corps.split("<m:rad>")[1].split("</m:rad>")[0]
        self.assertIn("<m:deg", racine)

    def test_accent_vecteur_ne_casse_pas_le_xml(self):
        corps = _xml(g.construire_document_word("T", r"$$\overrightarrow{AB}$$"))
        self.assertIn("m:groupChr", corps)
        self.assertEqual(corps.count("<m:groupChrPr>"), corps.count("</m:groupChrPr>"))

    def test_accents_lisibles_par_le_lecteur(self):
        # Le lecteur de Classinus n'affiche ni m:limUpp ni m:acc : la lettre disparaissait avec son accent.
        for latex, attendu in ((r"\hat{x}", "x\u0302"), (r"\vec{v}", "v\u20d7"), (r"\tilde{y}", "y\u0303")):
            corps = _xml(g.construire_document_word("T", f"$${latex}$$"))
            self.assertIn(attendu, corps)
            self.assertNotIn("m:limUpp", corps)
        corps = _xml(g.construire_document_word("T", r"$$\overline{AB} \overset{a}{=}$$"))
        self.assertIn("<m:bar>", corps)
        self.assertNotIn("m:limUpp", corps)

    def test_limite_et_indice_a_plusieurs_elements(self):
        corps = _xml(g.construire_document_word("T", r"$$\lim_{x \to 0} x + a_{i+1}$$"))
        self.assertIn("<m:func>", corps)
        self.assertIn("<m:limLow>", corps)
        self.assertIn("<m:boxPr/>", corps)

    def test_tableau_sans_bordure_noire_et_puces_en_texte(self):
        octets = g.construire_document_word("T", "| a |\n|---|\n| 1 |\n| 2 |\n\n- point")
        corps = _xml(octets)
        self.assertIn("<w:insideV w:val=\"nil\"/>", corps)
        self.assertIn("<w:tblCellMar>", corps)
        with zipfile.ZipFile(io.BytesIO(octets)) as archive:
            numerotation = archive.read("word/numbering.xml").decode()
        self.assertIn("\u2022", numerotation)
        self.assertNotIn("\uf0b7", numerotation)

    def test_formule_trop_longue_reste_en_texte(self):
        longue = "x+" * g.PARAMETRES["formule_longueur_max"]
        octets = g.construire_document_word("T", f"$${longue}$$")
        self.assertNotIn("<m:oMath>", _xml(octets))
        self.assertIn("x+x+", " ".join(_textes(octets)))

    def test_formule_non_fermee_reste_du_texte(self):
        octets = g.construire_document_word("T", "$$\\frac{1}{2}\n\nUn paragraphe normal.")
        self.assertIn("Un paragraphe normal.", _textes(octets))

    def test_formule_dans_une_cellule_de_tableau(self):
        corps = _xml(g.construire_document_word("T", "| a | b |\n|---|---|\n| $x^2$ | 2 |"))
        self.assertIn("<m:oMath>", corps)


class TestMiseEnPage(unittest.TestCase):
    def test_saut_de_page(self):
        for ligne in ("\\newpage", "\\pagebreak", "<pagebreak>", "<!-- pagebreak -->", "[saut de page]"):
            corps = _xml(g.construire_document_word("T", f"avant\n\n{ligne}\n\napres"))
            self.assertIn('w:type="page"', corps, ligne)
            self.assertNotIn("newpage", corps)

    def test_alignement_d_un_bloc(self):
        octets = g.construire_document_word("T", ":::centre\nUn\n\nDeux\n:::\n\nTrois")
        document = docx_lib.Document(io.BytesIO(octets))
        alignements = {p.text: p.alignment for p in document.paragraphs}
        self.assertEqual(alignements["Un"], docx_lib.enum.text.WD_ALIGN_PARAGRAPH.CENTER)
        self.assertEqual(alignements["Deux"], docx_lib.enum.text.WD_ALIGN_PARAGRAPH.CENTER)
        self.assertIsNone(alignements["Trois"])

    def test_souligne_et_barre(self):
        corps = _xml(g.construire_document_word("T", "<u>sous</u> et ~~bar~~"))
        self.assertIn("<w:u ", corps)
        self.assertIn("<w:strike/>", corps)


class TestImages(unittest.TestCase):
    def test_image_integree_avec_legende(self):
        with patch.object(g, "_telecharger_image", return_value=_png()):
            octets = g.construire_document_word("T", "![Ma legende](https://exemple.test/a.png)")
        self.assertIn("<w:drawing>", _xml(octets))
        self.assertIn("Ma legende", _textes(octets))

    def test_image_non_chargee_laisse_un_texte_et_un_avertissement(self):
        avertissements = []
        with patch.object(g, "_telecharger_image", side_effect=ValueError("introuvable")):
            octets = g.construire_document_word("T", "![Schema](https://exemple.test/b.png)", avertissements=avertissements)
        self.assertNotIn("<w:drawing>", _xml(octets))
        self.assertIn("[Image non disponible : Schema]", _textes(octets))
        self.assertIn("https://exemple.test/b.png", " ".join(avertissements))

    def test_libelle_anglais(self):
        with patch.object(g, "_telecharger_image", side_effect=ValueError("x")):
            octets = g.construire_document_word("T", "![Chart](https://exemple.test/b.png)", langue="en")
        self.assertIn("[Image unavailable: Chart]", _textes(octets))

    def test_nombre_maximal_d_images(self):
        lignes = "\n\n".join(f"![i{n}](https://exemple.test/{n}.png)" for n in range(3))
        with patch.dict(g.PARAMETRES, {"images_max": 2}), patch.object(g, "_telecharger_image", return_value=_png()):
            octets = g.construire_document_word("T", lignes)
        self.assertEqual(_xml(octets).count("<w:drawing>"), 2)

    def test_format_webp_converti_en_png(self):
        tampon = io.BytesIO()
        Image.new("RGB", (50, 50), "red").save(tampon, "WEBP")
        sortie, largeur, hauteur = g._preparer_image(tampon.getvalue())
        self.assertEqual(Image.open(io.BytesIO(sortie)).format, "PNG")
        self.assertEqual((largeur, hauteur), (50, 50))

    def test_image_trop_grande_refusee(self):
        with patch.dict(g.PARAMETRES, {"image_pixels_total_max": 100}):
            with self.assertRaises(ValueError):
                g._preparer_image(_png(200, 100))

    def test_adresse_interne_refusee_avant_tout_telechargement(self):
        from core.securite_url import UrlNonAutorisee

        with self.assertRaises(UrlNonAutorisee):
            g._telecharger_image("http://169.254.169.254/latest/meta-data/")


class TestPageDeGardeEtSommaire(unittest.TestCase):
    MD = "# Un\n\ntexte\n\n## Deux\n\n### Trois\n\n#### Quatre\n"

    def test_page_de_garde(self):
        octets = g.construire_document_word(
            "Mon titre", self.MD, page_de_garde=True, sous_titre="Sous", auteur="Boumi", date="12 décembre 2026"
        )
        textes = _textes(octets)
        self.assertEqual(textes[:4], ["Mon titre", "Sous", "Boumi", "12 décembre 2026"])
        self.assertIn('w:type="page"', _xml(octets))

    def test_sommaire_liste_les_titres_jusqu_au_niveau_trois(self):
        octets = g.construire_document_word("T", self.MD, sommaire=True)
        textes = _textes(octets)
        debut = textes.index("Sommaire")
        self.assertEqual([t.strip() for t in textes[debut + 1:debut + 4]], ["Un", "Deux", "Trois"])
        self.assertNotIn("Quatre", textes[debut + 1:debut + 5])
        corps = _xml(octets)
        self.assertIn("w:anchor=", corps)
        self.assertIn("TOC", corps)
        self.assertEqual(corps.count('w:fldCharType="begin"'), corps.count('w:fldCharType="end"'))

    def test_sommaire_en_anglais(self):
        octets = g.construire_document_word("T", self.MD, sommaire=True, langue="en")
        self.assertIn("Table of contents", _textes(octets))

    def test_signets_uniques_et_ancres_valides(self):
        corps = _xml(g.construire_document_word("T", self.MD, sommaire=True))
        noms = re.findall(r'<w:bookmarkStart w:id="\d+" w:name="([^"]+)"', corps)
        self.assertEqual(len(noms), len(set(noms)))
        identifiants = re.findall(r'<w:bookmarkStart w:id="(\d+)"', corps)
        self.assertEqual(len(identifiants), len(set(identifiants)))
        for ancre in re.findall(r'w:anchor="([^"]+)"', corps):
            self.assertIn(ancre, noms)

    def test_sans_titre_pas_de_sommaire_mais_pas_d_erreur(self):
        octets = g.construire_document_word("T", "juste du texte", sommaire=True)
        self.assertNotIn("Sommaire", _textes(octets))


class TestTextesVenantDeSupabase(unittest.TestCase):
    """Les mots écrits par le serveur viennent de la table textes_documents, le code ne sert que de repli."""

    MD = "# Un\n\ntexte\n\n## Deux\n"

    def setUp(self):
        from core import textes_documents as td

        self.td = td
        self.addCleanup(td._cache.vider)

    def test_le_titre_du_sommaire_vient_de_la_table(self):
        self.td._cache.mettre("tout", {("sommaire", "fr"): "Plan du document", ("sommaire", "en"): "Outline"})
        octets = g.construire_document_word("T", self.MD, sommaire=True)
        textes = _textes(octets)
        self.assertIn("Plan du document", textes)
        self.assertNotIn("Sommaire", textes)
        octets_en = g.construire_document_word("T", self.MD, sommaire=True, langue="en")
        self.assertIn("Outline", _textes(octets_en))

    def test_une_langue_ajoutee_dans_la_table_est_acceptee(self):
        self.td._cache.mettre("tout", {("sommaire", "es"): "Índice", ("sommaire", "fr"): "Sommaire"})
        octets = g.construire_document_word("T", self.MD, sommaire=True, langue="es")
        self.assertIn("Índice", _textes(octets))

    def test_texte_absent_dans_la_langue_prend_le_francais_de_la_table(self):
        self.td._cache.mettre("tout", {("sommaire", "fr"): "Sommaire modifié"})
        self.assertEqual(self.td.texte_document("sommaire", "en", "repli"), "Sommaire modifié")

    def test_table_vide_ou_injoignable_utilise_le_repli_du_code(self):
        self.td._cache.mettre("tout", {})
        octets = g.construire_document_word("T", self.MD, sommaire=True, langue="en")
        self.assertIn("Table of contents", _textes(octets))
        self.assertEqual(self.td.texte_document("inconnu", "fr", "repli"), "repli")

    def test_image_indisponible_vient_de_la_table(self):
        self.td._cache.mettre("tout", {("image_indisponible", "fr"): "(image absente : {alt})"})
        with patch.object(g, "_telecharger_image", side_effect=ValueError("introuvable")):
            octets = g.construire_document_word("T", "![schéma](https://exemple.org/a.png)")
        self.assertIn("(image absente : schéma)", " ".join(_textes(octets)))

    def test_le_cache_ne_relit_pas_la_base_a_chaque_document(self):
        lecture = MagicMock(return_value={("sommaire", "fr"): "S1"})
        cache = self.td.CacheArrierePlan("textes_documents_test", lambda cle: lecture(), 300)
        with patch.object(self.td, "_cache", cache):
            for _ in range(3):
                self.td.texte_document("sommaire", "fr", "repli")
        self.assertEqual(lecture.call_count, 1)


class TestStylesDeTitresSansBleuDuModele(unittest.TestCase):
    """Un titre ne doit jamais redevenir bleu : ni par son style, ni par son style caractère lié.

    Le lecteur de Classinus (docx-preview) applique le style lié (Heading1Char...) par dessus le titre.
    Le modèle Word de base y garde le bleu d'origine, donc les deux doivent dire la même chose.
    """

    NOMS = ["Title", "Subtitle"] + [f"Heading {n}" for n in range(1, 10)]
    BLEUS_DU_MODELE = {"365F91", "4F81BD", "17365D", "1F497D", "243F60"}

    def _styles(self, **options):
        octets = g.construire_document_word("T", "# Un\n\n## Deux\n\n### Trois\n\n#### Quatre\n", **options)
        return docx_lib.Document(io.BytesIO(octets)).styles

    def _couleur_et_police(self, style):
        rpr = style.element.find(qn("w:rPr"))
        couleur = rpr.find(qn("w:color")) if rpr is not None else None
        polices = rpr.find(qn("w:rFonts")) if rpr is not None else None
        return (
            None if couleur is None else (couleur.get(qn("w:val")), couleur.get(qn("w:themeColor"))),
            None if polices is None else polices.get(qn("w:ascii")),
        )

    def _verifier(self, **options):
        styles = self._styles(**options)
        par_id = {style.style_id: style for style in styles}
        for nom in self.NOMS:
            style = styles[nom]
            lien = style.element.find(qn("w:link")).get(qn("w:val"))
            lie = par_id[lien]
            (couleur, theme), police = self._couleur_et_police(style)
            self.assertIsNone(theme, f"{nom} garde une couleur du thème Office")
            self.assertNotIn(couleur, self.BLEUS_DU_MODELE, f"{nom} est resté bleu")
            self.assertEqual(self._couleur_et_police(lie), ((couleur, theme), police), f"{lien} diffère de {nom}")

    def test_sans_couleur_demandee(self):
        self._verifier()

    def test_avec_couleurs_et_polices_choisies(self):
        self._verifier(couleurs={"principale": "8B5E34", "accent": "E9A441", "texte": "2B2118"},
                       police="Calibri", police_titres="Georgia")


class TestSuiteDuDocument(unittest.TestCase):
    def test_la_suite_ajoute_le_contenu_et_refait_le_sommaire(self):
        debut = g.construire_document_word(
            "Rapport", "# Un\n\nA", page_de_garde=True, sommaire=True, langue="en", couleurs={"principale": "112233"}
        )
        suite = g.construire_document_word("ignore", "# Deux\n\nB\n\n## Deux bis\n\nC", document_existant=debut)
        textes = _textes(suite)
        self.assertEqual(textes[0], "Rapport")
        self.assertEqual(textes.count("Table of contents"), 1)
        sommaire = textes[textes.index("Table of contents") + 1:]
        self.assertEqual([t.strip() for t in sommaire[:3]], ["Un", "Deux", "Deux bis"])
        for texte in ("A", "B", "C"):
            self.assertIn(texte, textes)
        self.assertEqual(textes.count("ignore"), 0)

    def test_la_suite_garde_les_couleurs_du_debut(self):
        debut = g.construire_document_word("R", "[a](https://x.test)", couleurs={"principale": "112233"})
        suite = g.construire_document_word("R", "[b](https://y.test)", document_existant=debut)
        corps = _xml(suite)
        self.assertEqual(corps.count('w:val="112233"'), 2)
        self.assertIn("principale=112233", docx_lib.Document(io.BytesIO(suite)).core_properties.comments)

    def test_trois_parties_successives(self):
        octets = g.construire_document_word("R", "# P1\n\nun", sommaire=True)
        for n in (2, 3):
            octets = g.construire_document_word("R", f"# P{n}\n\ntexte {n}", document_existant=octets)
        textes = _textes(octets)
        self.assertEqual(textes.count("Sommaire"), 1)
        self.assertEqual([t.strip() for t in textes[textes.index("Sommaire") + 1:textes.index("Sommaire") + 4]], ["P1", "P2", "P3"])
        corps = _xml(octets)
        noms = re.findall(r'<w:bookmarkStart w:id="\d+" w:name="([^"]+)"', corps)
        self.assertEqual(len(noms), len(set(noms)))

    def test_document_sans_marque_est_accepte(self):
        simple = docx_lib.Document()
        simple.add_paragraph("Ancien texte")
        tampon = io.BytesIO()
        simple.save(tampon)
        suite = g.construire_document_word("R", "Nouveau", document_existant=tampon.getvalue())
        self.assertEqual(_textes(suite)[-2:], ["Ancien texte", "Nouveau"])

    def test_fichier_invalide_leve_une_erreur(self):
        with self.assertRaises(Exception):
            g.construire_document_word("R", "x", document_existant=b"pas un docx")


class FauxBucket:
    def __init__(self, contenu=None):
        self.contenu = contenu

    def get_public_url(self, chemin):
        return f"https://api.test/fichiers/r2/documents-ia/{chemin}"

    def download(self, chemin):
        if self.contenu is None:
            raise FileNotFoundError(chemin)
        return self.contenu


class TestLienDeSuite(unittest.TestCase):
    def _charger(self, url, contenu=b"octets"):
        from core import generation_documents as gd

        faux = MagicMock()
        faux.from_.return_value = FauxBucket(contenu)
        with patch.object(gd, "stockage_r2", faux):
            return gd.charger_document_word_precedent(url)

    UUID = "123e4567-e89b-12d3-a456-426614174000"

    def test_lien_valide(self):
        url = f"https://api.test/fichiers/r2/documents-ia/documents/{self.UUID}.docx"
        self.assertEqual(self._charger(url), b"octets")

    def test_liens_refuses(self):
        refuses = [
            "",
            "https://evil.test/a.docx",
            "http://169.254.169.254/latest/meta-data/",
            f"https://api.test/fichiers/r2/documents-ia/documents/../secrets/{self.UUID}.docx",
            f"https://api.test/fichiers/r2/documents-ia/documents/{self.UUID}.pdf",
            f"https://api.test/fichiers/r2/documents-ia/documents/{self.UUID}_apercu.pdf",
            "https://api.test/fichiers/r2/documents-ia/documents/pas-un-uuid.docx",
        ]
        for url in refuses:
            with self.assertRaises(ValueError, msg=url):
                self._charger(url)

    def test_fichier_introuvable(self):
        url = f"https://api.test/fichiers/r2/documents-ia/documents/{self.UUID}.docx"
        with self.assertRaises(ValueError):
            self._charger(url, contenu=None)


class TestOutilMcp(unittest.TestCase):
    URL = "https://api.test/fichiers/r2/documents-ia/documents/123e4567-e89b-12d3-a456-426614174000.docx"

    def setUp(self):
        from core import outils_generation_documents as o

        self.o = o
        self.fonction = o.generer_document_word.fn if hasattr(o.generer_document_word, "fn") else o.generer_document_word

    def test_partie_intermediaire_sans_apercu_ni_bibliotheque(self):
        resultat = {"url": self.URL, "url_apercu": None, "avertissements": ["image perdue"]}
        with patch.object(self.o, "_generer_docx", return_value=resultat) as generer, \
                patch.object(self.o, "_sauvegarder_generation_bibliotheque") as bibliotheque:
            texte = self.fonction("T", "# A", {}, MagicMock(), suite_a_venir=True)
        self.assertFalse(generer.call_args.kwargs["avec_apercu"])
        bibliotheque.assert_not_called()
        self.assertIn(f'suite_du_document="{self.URL}"', texte)
        self.assertIn("image perdue", texte)
        self.assertNotIn("--", texte)

    def test_derniere_partie_livre_et_range_dans_la_bibliotheque(self):
        resultat = {"url": self.URL, "url_apercu": "https://api.test/apercu.pdf", "avertissements": []}
        with patch.object(self.o, "_generer_docx", return_value=resultat) as generer, \
                patch.object(self.o, "_charger_document_word_precedent", return_value=b"avant") as charger, \
                patch.object(self.o, "_sauvegarder_generation_bibliotheque") as bibliotheque:
            texte = self.fonction("T", "# B", {}, MagicMock(), suite_du_document=self.URL)
        charger.assert_called_once_with(self.URL)
        self.assertEqual(generer.call_args.kwargs["document_existant"], b"avant")
        self.assertTrue(generer.call_args.kwargs["avec_apercu"])
        bibliotheque.assert_called_once()
        self.assertIn("Document généré", texte)
        self.assertIn("aperçu visuel", texte)

    def test_lien_de_suite_invalide_renvoie_un_message_clair(self):
        with patch.object(self.o, "_charger_document_word_precedent", side_effect=ValueError("lien invalide")), \
                patch.object(self.o, "_generer_docx") as generer:
            texte = self.fonction("T", "x", {}, MagicMock(), suite_du_document="https://evil.test/x.docx")
        self.assertEqual(texte, "Erreur : lien invalide")
        generer.assert_not_called()

    def test_description_demande_les_couleurs_et_explique_des_documents_longs(self):
        description = self.o._description_word()
        self.assertIn("couleurs", description)
        self.assertIn("suite_du_document", description)
        self.assertIn("suite_a_venir", description)
        self.assertNotIn("{polices}", description)


if __name__ == "__main__":
    unittest.main()


class TestTableauxSommaireEtLangue(unittest.TestCase):
    """Défauts trouvés en comparant le générateur aux bonnes pratiques (13/12/2026)."""

    MD = "# Un\n\n| A | B |\n|---|---|\n| x | y |\n| z | w |\n\n# Deux\n\nTexte.\n"

    def _construire(self, **options):
        from core.generation_word_riche import construire_document_word

        return construire_document_word("T", self.MD, **options)

    def _xml(self, contenu, nom="word/document.xml"):
        import zipfile

        return zipfile.ZipFile(io.BytesIO(contenu)).read(nom).decode()

    def test_entete_de_tableau_repetee_et_lignes_non_coupees(self):
        xml = self._xml(self._construire())
        self.assertEqual(xml.count("<w:tblHeader"), 1)
        self.assertEqual(xml.count("<w:cantSplit"), 3)

    def test_langue_declaree(self):
        self.assertIn('w:val="fr-FR"', self._xml(self._construire(), "word/styles.xml"))
        self.assertIn('w:val="en-US"', self._xml(self._construire(langue="en"), "word/styles.xml"))

    def test_sommaire_a_des_champs_de_numero_de_page_et_une_tabulation_a_points(self):
        xml = self._xml(self._construire(sommaire=True))
        self.assertEqual(xml.count("PAGEREF"), 2)
        self.assertIn('w:leader="dot"', xml)

    def test_numeros_renseignes_d_apres_les_pages(self):
        from core.generation_word_riche import _libelle, renseigner_numeros_sommaire

        contenu = self._construire(sommaire=True)
        pages = ["Page de garde", f"{_libelle('sommaire')} Un Deux", "Un\nTableau", "Deux\nTexte"]
        xml = self._xml(renseigner_numeros_sommaire(contenu, pages))
        self.assertRegex(xml, r'PAGEREF[^<]*</w:instrText>.*?<w:t[^>]*>3</w:t>')
        self.assertRegex(xml, r'<w:t[^>]*>4</w:t>')

    def test_titre_introuvable_garde_un_numero_vide(self):
        from core.generation_word_riche import _libelle, renseigner_numeros_sommaire

        contenu = self._construire(sommaire=True)
        xml = self._xml(renseigner_numeros_sommaire(contenu, ["garde", f"{_libelle('sommaire')} Un Deux", "rien"]))
        self.assertNotRegex(xml, r'<w:t[^>]*>[0-9]+</w:t>\s*</w:r>\s*<w:r><w:fldChar w:fldCharType="end"')

    def test_sans_sommaire_le_fichier_est_inchange(self):
        from core.generation_word_riche import document_a_un_sommaire, renseigner_numeros_sommaire

        contenu = self._construire()
        self.assertFalse(document_a_un_sommaire(contenu))
        self.assertEqual(renseigner_numeros_sommaire(contenu, ["a"]), contenu)
