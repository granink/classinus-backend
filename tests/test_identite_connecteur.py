"""Ce que le connecteur montre à Claude : nom, instructions, titres, skills (29/12/2026)."""

import asyncio
import unittest
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from core import identite_connecteur as ident
from core.libelles_outils_anglais import LIBELLES_OUTILS_EN
from core.registre_outils_affichage import REGISTRE_AFFICHAGE_OUTILS


class Titres(unittest.TestCase):
    def test_un_outil_interne_a_un_titre_en_francais_et_en_anglais(self):
        titre = ident.titre_outil("fusionner_pdf", None)
        libelle = REGISTRE_AFFICHAGE_OUTILS["fusionner_pdf"]["label"]
        self.assertEqual(titre, f"{libelle} ({LIBELLES_OUTILS_EN[libelle]})")

    def test_chaque_outil_avec_consigne_de_skill_a_un_libelle_traduit(self):
        for nom in ident.SKILLS_PAR_OUTIL:
            libelle = REGISTRE_AFFICHAGE_OUTILS[nom]["label"]
            self.assertIn(libelle, LIBELLES_OUTILS_EN, nom)

    def test_les_outils_du_connecteur_ont_un_titre_anglais_et_aucun_prefixe(self):
        from api.main import mcp_espace

        outils = {t.name: t for t in mcp_espace._tool_manager.list_tools()}
        self.assertEqual([n for n in outils if n.startswith("clovis_")], [])
        for nom in ident.TITRES_ANGLAIS_CONNECTEUR:
            if nom in outils:
                self.assertIn(ident.TITRES_ANGLAIS_CONNECTEUR[nom], outils[nom].title, nom)
        for retire in ("discuter_avec_clovis", "lire_memoire", "lister_comportements"):
            self.assertNotIn(retire, outils)


class Skills(unittest.TestCase):
    def test_la_consigne_est_ajoutee_seulement_aux_outils_concernes(self):
        self.assertIn("Créer un document Word (Create a Word document)", ident.description_outil("generer_document_word", "Fait un Word."))
        self.assertEqual(ident.description_outil("calculer_symbolique", "Calcule."), "Calcule.")

    def test_les_skills_montres_existent_et_les_consignes_ne_citent_qu_eux(self):
        racine = Path(__file__).resolve().parents[1] / "skills_plateforme"
        for dossier in ident.SKILLS_CONNECTEUR:
            self.assertTrue((racine / dossier / "SKILL.md").is_file(), dossier)
        cites = {s for liste in ident.SKILLS_PAR_OUTIL.values() for s in liste}
        self.assertTrue(cites <= set(ident.SKILLS_CONNECTEUR.values()), cites)

    def test_seuls_les_skills_montres_sont_des_ressources_avec_un_vrai_nom(self):
        serveur = MCPServer(name="essai")
        nombre = ident.declarer_skills_en_ressources(serveur)
        ressources = asyncio.run(serveur.list_resources())
        self.assertEqual(len(ressources), nombre)
        adresses = {str(r.uri) for r in ressources}
        self.assertIn("skill://classinus/documents-word/SKILL.md", adresses)
        self.assertNotIn("skill://classinus/animations/SKILL.md", adresses)
        self.assertEqual({r.name for r in ressources}, set(ident.SKILLS_CONNECTEUR.values()))


class ListeDesSkills(unittest.TestCase):
    lignes = [{"nom": "Animations", "slug": "animations"}, {"nom": "Word Documents", "slug": "documents-word"}]

    def test_classinus_voit_tout_et_le_connecteur_seulement_les_siens(self):
        from core import origine_appel, skills_actions

        voir = lambda: [v["nom"] for v in map(skills_actions._vu_par_l_appelant, self.lignes) if v]
        self.assertEqual(voir(), ["Animations", "Word Documents"])
        jeton = origine_appel.appel_externe.set(True)
        try:
            self.assertEqual(voir(), ["Créer un document Word (Create a Word document)"])
        finally:
            origine_appel.appel_externe.reset(jeton)


if __name__ == "__main__":
    unittest.main()
