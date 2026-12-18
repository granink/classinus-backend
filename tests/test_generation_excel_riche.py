"""Verifie le generateur Excel riche (13/12/2026) : couleurs choisies par l'IA, plusieurs feuilles, formats de colonnes,
largeurs, formules (nettoyees ou refusees), graphiques, valeurs invalides corrigees et signalees, impression,
suite d'un classeur en plusieurs appels, et comportement de l'outil MCP.
Sans appel reseau : faux stockage.
"""

import io
import os
import sys
import unittest
from datetime import date, datetime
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

from openpyxl import load_workbook

from core import generation_documents as docs
from core import generation_excel_riche as g

PREFIXE = "https://stock.test/generations/documents/"


def _stockage():
    """Faux stockage en memoire : upload, download, get_public_url."""
    fichiers = {}
    depot = MagicMock()
    depot.upload.side_effect = lambda chemin, contenu, *_a, **_k: fichiers.__setitem__(chemin, contenu)
    depot.download.side_effect = lambda chemin: fichiers[chemin]
    depot.get_public_url.side_effect = lambda chemin: PREFIXE + chemin.split("documents/", 1)[-1] if chemin != "documents/" else PREFIXE
    faux = MagicMock()
    faux.from_.return_value = depot
    return faux, fichiers


def _classeur(titre="Test", en_tetes=None, lignes=None, **kw):
    """Construit un classeur en memoire et le rouvre : (classeur, avertissements)."""
    avertissements = []
    plan = g.preparer_classeur(titre, en_tetes, lignes, avertissements=avertissements, **kw)
    octets = g.construire_classeur(plan, avertissements)
    return load_workbook(io.BytesIO(octets)), avertissements


class TestCouleursEtMiseEnForme(unittest.TestCase):
    def test_couleurs_choisies_par_l_ia(self):
        wb, _ = _classeur("Cuisine", ["a", "b"], [[1, 2]], options={"couleurs": {"principale": "0B5C7A", "accent": "E07A1F"}})
        entete = wb.active["A1"]
        self.assertEqual(entete.fill.fgColor.rgb[-6:], "0B5C7A")

    def test_couleurs_differentes_donnent_des_classeurs_differents(self):
        a, _ = _classeur("T", ["a"], [[1]], options={"couleurs": {"principale": "0B5C7A"}})
        b, _ = _classeur("T", ["a"], [[1]], options={"couleurs": {"principale": "7A1F4B"}})
        self.assertNotEqual(a.active["A1"].fill.fgColor.rgb, b.active["A1"].fill.fgColor.rgb)

    def test_sans_couleur_teinte_tiree_du_titre_et_non_generique(self):
        a, _ = _classeur("Recettes", ["a"], [[1]], options={})
        b, _ = _classeur("Budget", ["a"], [[1]], options={})
        self.assertNotEqual(a.active["A1"].fill.fgColor.rgb, b.active["A1"].fill.fgColor.rgb)
        self.assertNotIn(a.active["A1"].fill.fgColor.rgb[-6:], ("4F81BD", "D9E2F3", "000000"))

    def test_couleur_invalide_remplacee(self):
        wb, _ = _classeur("T", ["a"], [[1]], options={"couleurs": {"principale": "rouge vif", "texte": "pas une couleur"}})
        self.assertRegex(wb.active["A1"].fill.fgColor.rgb[-6:], r"^[0-9A-F]{6}$")

    def test_texte_d_entete_lisible_sur_fond_clair_et_sombre(self):
        sombre, _ = _classeur("T", ["a"], [[1]], options={"couleurs": {"principale": "10243F"}})
        clair, _ = _classeur("T", ["a"], [[1]], options={"couleurs": {"principale": "FFE680"}})
        self.assertEqual(sombre.active["A1"].font.color.rgb[-6:], "FFFFFF")
        self.assertNotEqual(clair.active["A1"].font.color.rgb[-6:], "FFFFFF")

    def test_police_hors_liste_remplacee(self):
        wb, _ = _classeur("T", ["a"], [[1]], options={"police": "Comic Papyrus"})
        self.assertEqual(wb.active["A2"].font.name, g.PARAMETRES["police"])
        wb2, _ = _classeur("T", ["a"], [[1]], options={"police": "georgia"})
        self.assertEqual(wb2.active["A2"].font.name, "Georgia")

    def test_en_tete_fige_filtre_largeurs_et_impression(self):
        wb, _ = _classeur("T", ["Nom", "Commentaire tres long pour elargir"], [["Awa", "x" * 30]] * 3)
        ws = wb.active
        self.assertEqual(ws.freeze_panes, "A2")
        self.assertEqual(ws.auto_filter.ref, "A1:B4")
        self.assertGreater(ws.column_dimensions["B"].width, ws.column_dimensions["A"].width)
        self.assertTrue(ws.sheet_properties.pageSetUpPr.fitToPage)
        self.assertEqual(ws.page_setup.fitToHeight, 0)
        self.assertEqual(ws.print_title_rows, "$1:$1")

    def test_paysage_quand_large(self):
        wb, _ = _classeur("T", [f"c{i}" for i in range(9)], [[1] * 9])
        self.assertEqual(wb.active.page_setup.orientation, "landscape")

    def test_largeur_demandee_respectee(self):
        wb, _ = _classeur("T", ["a", "b"], [[1, 2]], feuilles=[{"nom": "F", "en_tetes": ["a", "b"], "lignes": [[1, 2]], "largeurs": [30, 12]}])
        self.assertEqual(wb.active.column_dimensions["A"].width, 30)


class TestFormatsEtTypes(unittest.TestCase):
    def test_formats_par_liste_et_par_nom(self):
        wb, _ = _classeur("T", ["Prix", "Taux", "Jour"], [[1234.5, 0.15, "2026-12-13"]], formats=["montant", "pourcentage", "date"])
        ws = wb.active
        self.assertEqual(ws["A2"].number_format, "#,##0.00")
        self.assertEqual(ws["B2"].number_format, "0.0%")
        self.assertEqual(ws["C2"].number_format, "DD/MM/YYYY")
        self.assertIsInstance(ws["C2"].value, (date, datetime))
        wb2, _ = _classeur("T", ["Prix", "Taux"], [[1, 2]], formats={"taux": "pourcentage"})
        self.assertEqual(wb2.active["B2"].number_format, "0.0%")
        self.assertEqual(wb2.active["A2"].number_format, "General")

    def test_textes_convertis_en_nombres_dans_les_colonnes_numeriques(self):
        wb, avert = _classeur("T", ["a", "b", "c", "d"], [["12,5", "15%", "1 200,50 €", "1.234.567"]], formats=["decimal", "pourcentage", "montant", "entier"])
        ws = wb.active
        self.assertEqual(ws["A2"].value, 12.5)
        self.assertAlmostEqual(ws["B2"].value, 0.15)
        self.assertEqual(ws["C2"].value, 1200.5)
        self.assertEqual(ws["D2"].value, 1234567)
        self.assertEqual(avert, [])

    def test_texte_non_numerique_garde_et_signale(self):
        wb, avert = _classeur("T", ["a"], [["beaucoup"]], formats=["montant"])
        self.assertEqual(wb.active["A2"].value, "beaucoup")
        self.assertTrue(any("n'est pas un nombre" in a for a in avert))

    def test_sans_format_les_textes_restent_des_textes(self):
        wb, _ = _classeur("T", ["Code"], [["007"], ["12,5"]])
        self.assertEqual(wb.active["A2"].value, "007")
        self.assertEqual(wb.active["A3"].value, "12,5")

    def test_dates_iso_et_francaises(self):
        wb, avert = _classeur("T", ["d"], [["2026-12-13"], ["13/12/2026"], ["13/12/2026 14:30"], ["31/02/2026"]], formats=["date"])
        ws = wb.active
        self.assertEqual(ws["A2"].value.date() if isinstance(ws["A2"].value, datetime) else ws["A2"].value, date(2026, 12, 13))
        self.assertEqual(ws["A3"].value.date() if isinstance(ws["A3"].value, datetime) else ws["A3"].value, date(2026, 12, 13))
        self.assertEqual(ws["A4"].value.hour, 14)
        self.assertEqual(ws["A5"].value, "31/02/2026")
        self.assertTrue(any("pas une date" in a for a in avert))

    def test_format_inconnu_signale(self):
        _, avert = _classeur("T", ["a"], [[1]], formats=["monnaie_du_futur"])
        self.assertTrue(any("inconnu" in a for a in avert))

    def test_format_pour_colonne_inexistante_signale(self):
        _, avert = _classeur("T", ["a"], [[1]], formats={"zzz": "montant"})
        self.assertTrue(any("n'existe pas" in a for a in avert))


class TestValeursInvalides(unittest.TestCase):
    def test_caracteres_de_controle_retires(self):
        wb, avert = _classeur("T", ["a"], [["texte\x00avec\x07controle"]])
        self.assertEqual(wb.active["A2"].value, "texteavec" + "controle")
        self.assertTrue(avert)

    def test_texte_trop_long_coupe(self):
        wb, avert = _classeur("T", ["a"], [["x" * 40000]])
        self.assertEqual(len(wb.active["A2"].value), g.PARAMETRES["texte_max"])
        self.assertTrue(any("coupé" in a for a in avert))

    def test_liste_ou_objet_ecrit_en_texte(self):
        wb, avert = _classeur("T", ["a", "b"], [[{"x": 1}, [1, 2]]])
        self.assertIn('"x"', wb.active["A2"].value)
        self.assertEqual(wb.active["B2"].value, "[1, 2]")
        self.assertTrue(avert)

    def test_lignes_inegales_completees_ou_coupees(self):
        wb, avert = _classeur("T", ["a", "b"], [[1], [1, 2, 3]])
        ws = wb.active
        self.assertIsNone(ws["B2"].value)
        self.assertEqual(ws.max_column, 2)
        self.assertEqual(len(avert), 2)

    def test_ligne_sous_forme_de_dict(self):
        wb, _ = _classeur("T", ["Nom", "Note"], [{"Nom": "Awa", "Note": 15}])
        self.assertEqual([c.value for c in wb.active[2]], ["Awa", 15])

    def test_ligne_ni_liste_ni_dict_ignoree(self):
        wb, avert = _classeur("T", ["a"], [[1], "texte", [2]])
        self.assertEqual(wb.active.max_row, 3)
        self.assertTrue(avert)

    def test_nan_et_infini_laisses_vides(self):
        wb, avert = _classeur("T", ["a", "b"], [[float("nan"), float("inf")]])
        self.assertIsNone(wb.active["A2"].value)
        self.assertTrue(avert)

    def test_booleens_et_none(self):
        wb, _ = _classeur("T", ["a", "b"], [[True, None]])
        self.assertIs(wb.active["A2"].value, True)
        self.assertIsNone(wb.active["B2"].value)

    def test_pas_d_en_tetes_message_clair(self):
        with self.assertRaises(ValueError):
            g.preparer_classeur("T", feuilles=[{"nom": "F", "lignes": [[1]]}])
        with self.assertRaises(ValueError):
            g.preparer_classeur("T")

    def test_lignes_pas_une_liste_message_clair(self):
        with self.assertRaises(ValueError):
            g.preparer_classeur("T", ["a"], {"a": 1})

    def test_trop_de_cellules_refuse(self):
        with self.assertRaises(ValueError) as e:
            g.preparer_classeur("T", ["a", "b"], [[1, 2]] * (g.PARAMETRES["cellules_max"] // 2 + 1))
        self.assertIn("cellules", str(e.exception))

    def test_avertissements_plafonnes(self):
        _, avert = _classeur("T", ["a"], [[f"x\x00{i}"] for i in range(200)])
        self.assertLessEqual(len(avert), g.PARAMETRES["avertissements_max"] + 1)


class TestNomsDeFeuilles(unittest.TestCase):
    def test_nom_nettoye(self):
        self.assertEqual(g.nom_feuille("Budget : prévisions 2026"), "Budget  prévisions 2026")
        self.assertEqual(g.nom_feuille("01/08"), "0108")
        self.assertEqual(g.nom_feuille("'x'"), "x")
        self.assertEqual(g.nom_feuille(""), g.PARAMETRES["marque_titre_vide"])
        self.assertLessEqual(len(g.nom_feuille("a" * 80)), 31)

    def test_noms_en_double_distingues(self):
        wb, _ = _classeur("T", feuilles=[
            {"nom": "Ventes", "en_tetes": ["a"], "lignes": [[1]]},
            {"nom": "ventes", "en_tetes": ["a"], "lignes": [[2]]},
            {"nom": "VENTES", "en_tetes": ["a"], "lignes": [[3]]},
        ])
        self.assertEqual(len({n.lower() for n in wb.sheetnames}), 3)

    def test_plusieurs_feuilles(self):
        wb, _ = _classeur("T", feuilles=[
            {"nom": "Eleves", "en_tetes": ["Nom"], "lignes": [["Awa"]]},
            {"nom": "Notes", "en_tetes": ["Note"], "lignes": [[15]]},
        ])
        self.assertEqual(wb.sheetnames, ["Eleves", "Notes"])

    def test_trop_de_feuilles_refuse(self):
        feuilles = [{"nom": f"F{i}", "en_tetes": ["a"], "lignes": [[1]]} for i in range(g.PARAMETRES["feuilles_max"] + 1)]
        with self.assertRaises(ValueError):
            g.preparer_classeur("T", feuilles=feuilles)


class TestFormules(unittest.TestCase):
    def test_formule_gardee_vivante(self):
        wb, avert = _classeur("T", ["a"], [[1], [2], ["=SUM(A2:A3)"]])
        self.assertEqual(wb.active["A4"].value, "=SUM(A2:A3)")
        self.assertEqual(wb.active["A4"].data_type, "f")
        self.assertEqual(avert, [])

    def test_formule_francaise_convertie(self):
        wb, _ = _classeur("T", ["a", "b"], [[1, 2], ["=SOMME(A2;B2)", '=SI(A2>0;"oui";"non")']])
        self.assertEqual(wb.active["A3"].value, "=SUM(A2,B2)")
        self.assertEqual(wb.active["B3"].value, '=IF(A2>0,"oui","non")')

    def test_texte_entre_guillemets_non_modifie(self):
        wb, _ = _classeur("T", ["a"], [['=IF(A1>0;"SOMME(a;b)";"x")']])
        self.assertIn('"SOMME(a;b)"', wb.active["A2"].value)

    def test_nom_de_fonction_en_majuscules(self):
        wb, _ = _classeur("T", ["a"], [["=sum(A1:A1)"]])
        self.assertEqual(wb.active["A2"].value, "=SUM(A1:A1)")

    def test_formules_dangereuses_gardees_en_texte(self):
        dangereuses = [
            '=HYPERLINK("http://x.test","clic")',
            '=WEBSERVICE("http://x.test")',
            "=cmd|' /C calc'!A0",
            "=[autre.xlsx]Feuil1!A1",
            '=IMPORTXML("http://x.test","//a")',
            "=CALL(\"x\")",
        ]
        wb, avert = _classeur("T", ["a"], [[f] for f in dangereuses])
        for numero in range(2, 2 + len(dangereuses)):
            self.assertEqual(wb.active.cell(row=numero, column=1).data_type, "s", dangereuses[numero - 2])
        self.assertTrue(any("formule non écrite" in a for a in avert))

    def test_formule_mal_fermee_gardee_en_texte(self):
        wb, avert = _classeur("T", ["a", "b"], [["=SUM(A2:A3", '="ouvert']])
        self.assertEqual(wb.active["A2"].data_type, "s")
        self.assertEqual(wb.active["B2"].data_type, "s")
        self.assertEqual(len(avert), 2)

    def test_formule_trop_longue_refusee(self):
        wb, _ = _classeur("T", ["a"], [["=" + "1+" * 5000 + "1"]])
        self.assertEqual(wb.active["A2"].data_type, "s")

    def test_signes_en_debut_de_texte_restent_du_texte(self):
        wb, _ = _classeur("T", ["a"], [["+cmd|' /C calc'!A0"], ["-3 degres"], ["@SUM(1)"]])
        for numero in (2, 3, 4):
            self.assertEqual(wb.active.cell(row=numero, column=1).data_type, "s")


class TestGraphiques(unittest.TestCase):
    DONNEES = [["Janvier", 10, 5], ["Fevrier", 20, 8], ["Mars", 15, 12]]

    def _avec(self, graphique, en_tetes=("Mois", "Ventes", "Couts")):
        return _classeur("T", list(en_tetes), self.DONNEES, graphiques=[graphique])

    def test_chaque_type(self):
        for type_graphique in g.PARAMETRES["types_graphique"]:
            wb, avert = self._avec({"type": type_graphique, "titre": "Mon graphique", "categories": "Mois", "valeurs": ["Ventes"]})
            self.assertEqual(len(wb.active._charts), 1, type_graphique)
            self.assertEqual(avert, [], type_graphique)

    def test_valeurs_detectees_si_absentes(self):
        wb, _ = self._avec({"type": "colonnes", "categories": "Mois"})
        self.assertEqual(len(wb.active._charts), 1)

    def test_numero_de_colonne_accepte(self):
        wb, avert = self._avec({"type": "ligne", "categories": 1, "valeurs": [2, 3]})
        self.assertEqual(len(wb.active._charts), 1)
        self.assertEqual(avert, [])

    def test_colonne_introuvable_signalee(self):
        wb, avert = self._avec({"type": "colonnes", "categories": "Mois", "valeurs": ["Zzz"]})
        self.assertEqual(len(wb.active._charts), 0)
        self.assertTrue(any("introuvable" in a for a in avert))

    def test_graphique_sans_donnees_signale(self):
        wb, avert = _classeur("T", ["a", "b"], [], graphiques=[{"type": "colonnes"}])
        self.assertEqual(len(wb.active._charts), 0)
        self.assertTrue(avert)

    def test_type_inconnu_remplace(self):
        wb, avert = self._avec({"type": "radar", "categories": "Mois", "valeurs": ["Ventes"]})
        self.assertEqual(len(wb.active._charts), 1)
        self.assertTrue(any("inconnu" in a for a in avert))

    def test_camembert_une_seule_colonne(self):
        wb, avert = self._avec({"type": "camembert", "categories": "Mois", "valeurs": ["Ventes", "Couts"]})
        self.assertEqual(len(wb.active._charts), 1)
        self.assertTrue(any("camembert" in a for a in avert))

    def test_couleurs_des_series_viennent_du_classeur(self):
        avertissements = []
        plan = g.preparer_classeur("T", ["Mois", "V", "C"], self.DONNEES, options={"couleurs": {"principale": "0B5C7A", "accent": "E07A1F"}},
                                   graphiques=[{"type": "colonnes", "categories": "Mois", "valeurs": ["V", "C"]}], avertissements=avertissements)
        octets = g.construire_classeur(plan, avertissements)
        import zipfile
        with zipfile.ZipFile(io.BytesIO(octets)) as z:
            graphique = z.read([n for n in z.namelist() if n.startswith("xl/charts/chart")][0]).decode()
        self.assertIn("0B5C7A", graphique.upper())
        self.assertIn("E07A1F", graphique.upper())

    def test_axes_visibles(self):
        import zipfile
        plan = g.preparer_classeur("T", ["Mois", "V"], self.DONNEES, graphiques=[{"type": "ligne", "categories": "Mois", "valeurs": ["V"]}])
        octets = g.construire_classeur(plan)
        with zipfile.ZipFile(io.BytesIO(octets)) as z:
            graphique = z.read([n for n in z.namelist() if n.startswith("xl/charts/chart")][0]).decode()
        self.assertNotIn('<c:delete val="1"', graphique)

    def test_graphique_sous_les_donnees_si_peu_de_lignes_et_a_droite_sinon(self):
        petit, _ = self._avec({"type": "colonnes", "categories": "Mois", "valeurs": ["Ventes"]})
        ancre = petit.active._charts[0].anchor._from
        self.assertEqual((ancre.col, ancre.row >= 4), (0, True))
        grand, _ = _classeur("T", ["Mois", "V"], [["m", 1]] * 60, graphiques=[{"type": "colonnes", "categories": "Mois", "valeurs": ["V"]}])
        ancre = grand.active._charts[0].anchor._from
        self.assertGreater(ancre.col, 1)

    def test_plusieurs_graphiques_empiles(self):
        wb, _ = _classeur("T", ["Mois", "V"], self.DONNEES, graphiques=[
            {"type": "colonnes", "categories": "Mois", "valeurs": ["V"]},
            {"type": "ligne", "categories": "Mois", "valeurs": ["V"]},
        ])
        self.assertEqual(len(wb.active._charts), 2)
        lignes = {c.anchor._from.row for c in wb.active._charts}
        self.assertEqual(len(lignes), 2)


class TestSuiteEnPlusieursAppels(unittest.TestCase):
    def test_suite_ajoute_les_lignes_et_garde_le_style(self):
        faux, fichiers = _stockage()
        with patch.object(docs, "stockage_r2", faux):
            premier = docs.generer_xlsx(
                "Mon suivi", ["Mois", "Ventes"], [["Jan", 10], ["Fev", 20]],
                options={"couleurs": {"principale": "7A1F4B"}, "police": "Georgia"},
                formats=["texte", "montant"], graphiques=[{"type": "colonnes", "categories": "Mois", "valeurs": ["Ventes"]}],
                garder_source=True,
            )
            precedent = docs.charger_classeur_precedent(premier["url"])
            second = docs.generer_xlsx(
                "Titre ignoré", ["Mois", "Ventes"], [["Mar", 15]], options={"couleurs": {}}, classeur_precedent=precedent,
            )
        classeur = load_workbook(io.BytesIO(fichiers[second["chemin"]]))
        ws = classeur.active
        self.assertEqual(second["titre"], "Mon suivi")
        self.assertEqual(ws.max_row, 4)
        self.assertEqual([c.value for c in ws["A"]][1:], ["Jan", "Fev", "Mar"])
        self.assertEqual(ws["A1"].fill.fgColor.rgb[-6:], "7A1F4B")
        self.assertEqual(ws["B4"].number_format, "#,##0.00")
        self.assertEqual(ws["A2"].font.name, "Georgia")
        self.assertEqual(len(ws._charts), 1)

    def test_suite_dans_une_nouvelle_feuille(self):
        faux, _ = _stockage()
        with patch.object(docs, "stockage_r2", faux):
            premier = docs.generer_xlsx("Classeur", feuilles=[{"nom": "A", "en_tetes": ["x"], "lignes": [[1]]}], garder_source=True)
            precedent = docs.charger_classeur_precedent(premier["url"])
        plan = g.preparer_classeur("Classeur", feuilles=[{"nom": "B", "en_tetes": ["y"], "lignes": [[2]]}], precedent=precedent)
        self.assertEqual([f["nom"] for f in plan["feuilles"]], ["A", "B"])

    def test_suite_avec_en_tetes_differents_signalee(self):
        precedent = g.preparer_classeur("C", ["a", "b"], [[1, 2]])
        avert = []
        plan = g.preparer_classeur("C", ["a", "z"], [[3, 4]], precedent=precedent, avertissements=avert)
        self.assertEqual(plan["feuilles"][0]["en_tetes"], ["a", "b"])
        self.assertEqual(len(plan["feuilles"][0]["lignes"]), 2)
        self.assertTrue(any("en-têtes différents" in a for a in avert))

    def test_suite_peut_ajouter_un_graphique(self):
        precedent = g.preparer_classeur("C", ["m", "v"], [["a", 1]])
        plan = g.preparer_classeur("C", ["m", "v"], [["b", 2]], precedent=precedent,
                                   graphiques=[{"type": "ligne", "categories": "m", "valeurs": ["v"]}])
        octets = g.construire_classeur(plan)
        wb = load_workbook(io.BytesIO(octets))
        self.assertEqual(len(wb.active._charts), 1)

    def test_suite_ne_modifie_pas_le_plan_precedent(self):
        precedent = g.preparer_classeur("C", ["a"], [[1]])
        g.preparer_classeur("C", ["a"], [[2]], precedent=precedent)
        self.assertEqual(len(precedent["feuilles"][0]["lignes"]), 1)

    def test_lien_quelconque_refuse(self):
        faux, _ = _stockage()
        with patch.object(docs, "stockage_r2", faux):
            for mauvais in ("https://autre.test/x.xlsx", "file:///etc/passwd", PREFIXE + "../../secret.xlsx", PREFIXE + "pas-un-uuid.xlsx", ""):
                with self.assertRaises(ValueError):
                    docs.charger_classeur_precedent(mauvais)

    def test_lien_inconnu_message_clair(self):
        faux, _ = _stockage()
        with patch.object(docs, "stockage_r2", faux):
            with self.assertRaises(ValueError) as e:
                docs.charger_classeur_precedent(PREFIXE + "00000000-0000-0000-0000-000000000000.xlsx")
        self.assertIn("introuvable", str(e.exception))

    def test_source_gardee_seulement_pour_une_partie_intermediaire(self):
        faux, fichiers = _stockage()
        with patch.object(docs, "stockage_r2", faux):
            docs.generer_xlsx("Final", ["a"], [[1]])
        self.assertFalse([c for c in fichiers if c.endswith(g.PARAMETRES["suffixe_source"])])

    def test_source_trop_grosse_refusee(self):
        with patch.dict(g.PARAMETRES, {"source_max_caracteres": 50}):
            with self.assertRaises(ValueError):
                g.serialiser_source(g.preparer_classeur("T", ["a"], [["x" * 100]]))

    def test_source_invalide_refusee(self):
        with self.assertRaises(Exception):
            g.lire_source(b'{"pas": "un plan"}')


class TestOutilMcp(unittest.TestCase):
    def setUp(self):
        from core import outils_generation_documents as o

        self.o = o
        self.faux, self.fichiers = _stockage()
        self.ctx = MagicMock()
        self.controle = {"verifie": True, "erreurs": [], "valeurs": []}

    def _appel(self, **kw):
        with patch.object(docs, "stockage_r2", self.faux), patch.object(
            docs, "verifier_formules", side_effect=lambda _c: self.controle
        ), patch.object(self.o, "_sauvegarder_generation_bibliotheque") as biblio:
            texte = self.o.generer_document_excel(ctx=self.ctx, **kw)
        return texte, biblio

    def test_classeur_final_range_en_bibliotheque(self):
        texte, biblio = self._appel(titre="Notes", couleurs={"principale": "0B5C7A"}, en_tetes=["Nom", "Note"], lignes=[["Awa", 15]])
        self.assertTrue(texte.startswith("Document généré : "))
        biblio.assert_called_once()
        self.assertEqual(biblio.call_args[0][2], "Notes.xlsx")

    def test_partie_intermediaire_pas_en_bibliotheque(self):
        texte, biblio = self._appel(titre="Notes", couleurs={}, en_tetes=["a"], lignes=[[1]], suite_a_venir=True)
        self.assertTrue(texte.startswith("Partie enregistrée"))
        self.assertIn("suite_du_classeur", texte)
        biblio.assert_not_called()

    def test_suite_complete_de_bout_en_bout(self):
        texte, _ = self._appel(titre="Suivi", couleurs={"principale": "7A1F4B"}, en_tetes=["a"], lignes=[[1]], suite_a_venir=True)
        lien = texte.split("Partie enregistrée : ")[1].split("\n")[0]
        texte2, biblio = self._appel(titre="Autre", couleurs={}, en_tetes=["a"], lignes=[[2]], suite_du_classeur=lien)
        self.assertTrue(texte2.startswith("Document généré : "))
        self.assertEqual(biblio.call_args[0][2], "Suivi.xlsx")

    def test_suite_refusee_si_lien_invalide(self):
        texte, _ = self._appel(titre="R", couleurs={}, en_tetes=["a"], lignes=[[1]], suite_du_classeur="https://autre.test/x.xlsx")
        self.assertTrue(texte.startswith("Erreur : suite_du_classeur"))

    def test_donnees_invalides_message_clair_pour_le_modele(self):
        texte, biblio = self._appel(titre="R", couleurs={})
        self.assertTrue(texte.startswith("Erreur : Il manque les données"))
        biblio.assert_not_called()

    def test_avertissements_transmis_au_modele(self):
        texte, _ = self._appel(titre="R", couleurs={}, en_tetes=["a"], lignes=[["=HYPERLINK(\"http://x.test\",\"c\")"]])
        self.assertIn("Attention : ", texte)
        self.assertIn("formule non écrite", texte)

    def test_erreurs_et_valeurs_du_recalcul_transmises(self):
        self.controle = {"verifie": True, "erreurs": ["Notes!B3 = #DIV/0!"], "valeurs": ["Notes!B2 = 15"]}
        texte, _ = self._appel(titre="R", couleurs={}, en_tetes=["a"], lignes=[[1]])
        self.assertIn("Attention : Formule en erreur, à corriger : Notes!B3 = #DIV/0!", texte)
        self.assertIn("Valeurs calculées : Notes!B2 = 15", texte)

    def test_recalcul_impossible_signale(self):
        self.controle = {"verifie": False, "erreurs": [], "valeurs": []}
        texte, _ = self._appel(titre="R", couleurs={}, en_tetes=["a"], lignes=[[1]])
        self.assertIn("pas pu être vérifiées", texte)

    def test_partie_intermediaire_sans_recalcul(self):
        with patch.object(docs, "stockage_r2", self.faux), patch.object(docs, "verifier_formules") as v:
            self.o.generer_document_excel(ctx=self.ctx, titre="R", couleurs={}, en_tetes=["a"], lignes=[[1]], suite_a_venir=True)
        v.assert_not_called()

    def test_description_donne_la_consigne_de_couleurs_et_de_suite(self):
        doc = self.o.generer_document_excel.__doc__ or ""
        self.assertIn("TOI-MÊME", doc)
        self.assertIn("suite_a_venir", doc)
        self.assertIn("montant", doc)
        self.assertIn("graphiques", doc)
        self.assertNotIn("{formats}", doc)
        self.assertNotIn("{polices}", doc)

    def test_couleurs_obligatoires_dans_la_signature(self):
        import inspect

        self.assertIs(inspect.signature(self.o.generer_document_excel).parameters["couleurs"].default, inspect.Parameter.empty)


class TestGrosVolume(unittest.TestCase):
    def test_cent_mille_lignes(self):
        import time

        debut = time.monotonic()
        plan = g.preparer_classeur("Gros", ["n", "carre"], [[i, i * i] for i in range(100_000)])
        octets = g.construire_classeur(plan)
        self.assertLess(time.monotonic() - debut, 60)
        self.assertEqual(load_workbook(io.BytesIO(octets)).active.max_row, 100_001)


class TestPortagesDeLAutreSession(unittest.TestCase):
    def _plan(self, feuilles):
        avert = []
        plan = g.preparer_classeur("T", None, None, feuilles=feuilles, avertissements=avert)
        return load_workbook(io.BytesIO(g.construire_classeur(plan, avert))), avert

    def _feuille(self, lignes, **autres):
        return {"nom": "Ventes", "en_tetes": ["Article", "Qte", "Prix", "Montant"], "lignes": lignes, **autres}

    def test_totaux_formats_et_graphique_series(self):
        wb, avert = self._plan([self._feuille(
            [["Riz", 3, 1500, "=B2*C2"]], totaux={"Montant": "somme"}, formats={"Prix": "montant"},
            graphiques=[{"type": "colonnes", "categories": "Article", "series": ["Montant"], "titre_x": "A"}],
        )])
        f = wb["Ventes"]
        self.assertEqual(avert, [])
        self.assertEqual(f["D3"].value, "=SUM(D2:D2)")
        self.assertEqual(len(f._charts), 1)

    def test_cellules_libres_et_formats(self):
        wb, _ = self._plan([self._feuille(
            [["Riz", 3, 1500, "=B2*C2*$H$1"]], cellules={"G1": "Taux", "H1": 0.18}, formats_cellules={"H1": "pourcentage"},
        )])
        f = wb["Ventes"]
        self.assertEqual(f["H1"].value, 0.18)
        self.assertIn("%", f["H1"].number_format)

    def test_dates_iso_converties(self):
        wb, _ = self._plan([{"nom": "D", "en_tetes": ["Jour"], "lignes": [["2026-12-13"]]}])
        self.assertIsInstance(wb["D"]["A2"].value, (date, datetime))

    def test_formules_interdites_ecrites_en_texte(self):
        for formule in ('=WEBSERVICE("http://x.test")', "='file:///etc/passwd'#$S.A1", "=cmd|' /C calc'!A0"):
            wb, avert = self._plan([self._feuille([[formule]])])
            self.assertEqual(wb["Ventes"]["A2"].data_type, "s", formule)
            self.assertTrue(avert, formule)

    def test_noms_de_feuilles_en_double(self):
        wb, _ = self._plan([self._feuille([]), self._feuille([])])
        self.assertEqual(len(wb.sheetnames), 2)
        self.assertEqual(len(set(wb.sheetnames)), 2)

    def test_demande_vide_refusee(self):
        with self.assertRaises(ValueError):
            g.preparer_classeur("T", None, None, feuilles=[], avertissements=[])

    @unittest.skipUnless(__import__("core.conversion_office", fromlist=["x"]).conversion_disponible(), "LibreOffice absent")
    def test_le_recalcul_signale_les_erreurs(self):
        from core import recalcul_excel

        plan = g.preparer_classeur("T", None, None, feuilles=[self._feuille([["Riz", 3, 1500, "=B2*C2"], ["Mil", 0, 900, "=C3/B3"]])], avertissements=[])
        controle = recalcul_excel.verifier_formules(g.construire_classeur(plan, []))
        self.assertTrue(controle["verifie"])
        self.assertIn("#DIV/0!", controle["erreurs"][0])


if __name__ == "__main__":
    unittest.main()
