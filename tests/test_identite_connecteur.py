"""Ce que le connecteur montre à Claude : nom, instructions, titres, skills (29/12/2026)."""

import asyncio
import re
import unittest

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
        self.assertIn("Word Documents", ident.description_outil("generer_document_word", "Fait un Word."))
        self.assertEqual(ident.description_outil("calculer_symbolique", "Calcule."), "Calcule.")

    def test_les_skills_cites_existent(self):
        from pathlib import Path

        racine = Path(__file__).resolve().parents[1] / "skills_plateforme"
        noms = {
            re.search(r'^name:\s*"?([^"\n]+)"?', f.read_text(encoding="utf-8"), re.M).group(1)
            for f in racine.glob("*/SKILL.md")
        }
        cites = {s for liste in ident.SKILLS_PAR_OUTIL.values() for s in liste}
        self.assertTrue(cites <= noms, cites - noms)

    def test_les_skills_officiels_sont_des_ressources(self):
        serveur = MCPServer(name="essai")
        nombre = ident.declarer_skills_en_ressources(serveur)
        adresses = {str(r.uri) for r in asyncio.run(serveur.list_resources())}
        self.assertEqual(len(adresses), nombre)
        self.assertIn("skill://classinus/documents-word/SKILL.md", adresses)


if __name__ == "__main__":
    unittest.main()
