# Copyright (c) 2026 Bourama. All rights reserved. See LICENSE.
"""Structure des longs documents : redites, parties de fin, titres en double, numérotation."""
import unittest
from unittest.mock import patch

from core import document_long_structure as s


class RedacteurSimule(unittest.TestCase):
    def _rediger(self, reponses, format_="word"):
        from core import document_long as dl

        etat = dl.creer_etat("T", format_, [{"titre": "System GMM", "pages": 10}], "", {}, "fr", "u")
        consignes = []
        file = iter(reponses)

        def ecrire(systeme, consigne, **_k):
            consignes.append(consigne)
            return next(file)

        with patch.object(dl, "ecrire_texte", ecrire), patch.object(dl._sources, "active", return_value=False):
            for _ in reponses:
                dl._avancer_chapitre(etat, 0)
        return dl, etat, consignes

    def test_titres_rappeles_et_interdits_a_la_suite(self):
        _, _, consignes = self._rediger(["## Principe\n\nA.\n\n### Instruments\n\nB.", "## Tests\n\nC."])
        self.assertIn("TITRES DÉJÀ ÉCRITS", consignes[1])
        self.assertIn("- Principe\n  - Instruments", consignes[1])
        self.assertNotIn("ajoute de nouvelles sous-sections", consignes[1])

    def test_reprise_du_chapitre_depuis_le_debut_ecartee(self):
        debut = "## 4.1 Principe\n\nA.\n\n## 4.2 Instruments\n\nB."
        dl, etat, _ = self._rediger([debut, debut + "\n\n## 4.3 Tests\n\nC."])
        texte = etat["chapitres"][0]["texte"]
        self.assertEqual(texte.count("Principe"), 1)
        self.assertEqual(texte.count("Instruments"), 1)
        self.assertIn("C.", texte)

    def test_une_reponse_qui_ne_fait_que_repeter_termine_le_chapitre(self):
        debut = "## Principe\n\nA.\n\n## Instruments\n\nB."
        _, etat, _ = self._rediger([debut, "## Principe\n\nA bis."])
        self.assertTrue(etat["chapitres"][0]["fini"])
        self.assertNotIn("A bis", etat["chapitres"][0]["texte"])

    def test_deux_fins_annoncees_terminent_un_chapitre_court(self):
        _, etat, _ = self._rediger(["## A\n\nUn.\n<<FIN>>", "## B\n\nDeux.\n<<FIN>>"])
        self.assertTrue(etat["chapitres"][0]["fini"])

    def test_diapositives_inchangees(self):
        _, etat, _ = self._rediger(["## Principe\n\n- a", "## Principe\n\n- b"], "powerpoint")
        self.assertEqual(etat["chapitres"][0]["texte"].count("## Principe"), 2)


class StructureTest(unittest.TestCase):
    def test_sous_section_en_cours_rappelee_garde_sa_suite(self):
        suite = s.retirer_redites("## A\n\nun\n\n## B\n\ndeux", "## B\n\ntrois\n\n## C\n\nquatre")
        self.assertEqual(suite, "trois\n\n## C\n\nquatre")

    def test_meme_sous_titre_sous_deux_parents_garde(self):
        suite = s.retirer_redites("## A\n\n### Exemple\n\nun", "## B\n\n### Exemple\n\ndeux")
        self.assertIn("### Exemple", suite)

    def test_parties_de_fin_une_seule_fois_a_la_fin_en_francais_et_en_anglais(self):
        texte = (
            "## A\n\nun\n\n## Sources\n\n- [x](u)\n\n## Pièges et erreurs fréquentes\n\n- p\n\n"
            "## B\n\ndeux\n\n## Pour aller plus loin\n\n- q\n\n## Sources\n\n- [x](u)\n- [y](v)"
        )
        rendu = s.regrouper_fin(texte)
        self.assertEqual(rendu.count("## Sources"), 1)
        self.assertEqual(rendu.count("- [x](u)"), 1)
        rangs = [rendu.index(t) for t in ("## A", "## B", "## Pièges", "## Pour aller", "## Sources")]
        self.assertEqual(rangs, sorted(rangs))
        anglais = s.regrouper_fin("## Sources\n\n- a\n\n## Model\n\nx\n\n## Sources\n\n- b")
        self.assertEqual(anglais, "## Model\n\nx\n\n## Sources\n\n- a\n\n- b")

    def test_ajout_tardif_place_avant_les_sources(self):
        avant, suite, apres = s.inserer_avant_fin("## A\n\nx\n\n## Sources\n\n- y", "### Tard\n\nz")
        self.assertEqual((avant, suite, apres), ("## A\n\nx", "### Tard\n\nz", "## Sources\n\n- y"))

    def test_sous_titre_sous_les_pieges_reste_avec_eux(self):
        existant = "## A\n\n## Pièges\n\n### Un"
        self.assertEqual(s.inserer_avant_fin(existant, "### Deux"), (existant, "### Deux", ""))

    def test_formule_ouverte_refermee(self):
        rendu = s.reparer_formules("$$\n\n\\Delta y=1,\n\navec la suite du texte.\n\n\\mathbb{E}[x]=0.")
        self.assertEqual(rendu.count("$$"), 4)
        self.assertIn("avec la suite du texte.", rendu)

    def test_formule_fermee_intacte(self):
        for texte in ("$$\nx_{it}\n$$", "$$a=1$$", "```\n$$\n```"):
            self.assertEqual(s.reparer_formules(texte), texte)

    def test_plan_d_introduction_non_numerote(self):
        chapitres = [{"titre": "Plan détaillé et notations"}, {"titre": "Rappels"}]
        self.assertEqual(s.numeros(chapitres), [0, 1])
        self.assertEqual(s.numeros([{"titre": "Plan d'affaires"}]), [1])
        self.assertEqual(s.chapitre_numerote(0, "Plan détaillé", "## But\n\nx"), "# Plan détaillé\n\n## But\n\nx")

    def test_titre_du_chapitre_reecrit_retire(self):
        for ligne in ("## Chapitre 5 : System GMM", "# 5. System GMM", "**System GMM**", "## Chapter 5: System GMM"):
            self.assertEqual(s.sans_titres_en_double(ligne + "\n\nCorps.", "System GMM"), "Corps.", ligne)

    def test_titre_repete_dans_l_encadre_retire(self):
        rendu = s.sans_titres_en_double("## Instruments\n\n:::info\n**Instruments**\nTexte.\n:::", "GMM")
        self.assertEqual(rendu, "## Instruments\n\n:::info\nTexte.\n:::")

    def test_numerotation_faite_par_classinus(self):
        texte = (
            "### 7.3 Principe\n\nun\n\n#### a) Cas\n\n### Section 9 : Tests\n\n```\n# 3. commentaire\n```\n\n"
            "### Sources\n\n- s"
        )
        rendu = s.chapitre_numerote(2, "Chapitre 4 : System GMM", texte)
        for attendu in ("# 2. System GMM", "## 2.1 Principe", "### 2.1.1 a) Cas", "## 2.2 Tests", "# 3. commentaire"):
            self.assertIn(attendu, rendu)
        self.assertIn("## Sources", rendu)

    def test_mots_ordinaires_pas_pris_pour_des_numeros(self):
        for titre in ("2024 en bref", "Partie civile", "3 méthodes"):
            self.assertEqual(s.sans_numero(titre), titre)


if __name__ == "__main__":
    unittest.main()


def test_sources_en_notes_restent_visibles_sous_sources():
    texte = s.chapitre_numerote(1, "T", "Fait[^1].\n\n## Sources\n\n[^1]: INS, https://ins.tn")
    assert "- INS, https://ins.tn" in texte and "[^1]: INS" in texte


def test_partie_de_fin_vide_ou_remplie_d_images():
    texte = s.chapitre_numerote(1, "T", "Texte.\n\n## Sources\n\n![a](https://x.tn/1.jpg)")
    assert "Sources" not in texte and "1.jpg" not in texte


def test_une_image_une_seule_fois_et_jamais_deux_a_la_suite():
    vues = set()
    premier = s.sans_images_repetees("![a (source)](u1)\n\n![b](u2)\n\nTexte", vues)
    assert premier == "![a](u1)\n\nTexte"
    assert s.sans_images_repetees("![a](u1)\n\nSuite", vues).strip() == "Suite"
