"""
Parties masquées (core/fonctions_desactivees.py) : la coupure retire bien ce qu'il faut, garde le
reste, et reste réversible. Aucun accès réseau.
"""
import re
import unittest
from pathlib import Path
from unittest import mock

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from core import fonctions_desactivees as f
from core.erreurs import MESSAGES_EN, MESSAGES_FR

RACINE = Path(__file__).parent
TOUT_OUVERT = {cle: False for cle in f.MASQUAGE}


def _catalogue(noms):
    return [{"function": {"name": n}} for n in noms], {n: {} for n in noms}


class Catalogue(unittest.TestCase):
    def test_les_outils_masques_sont_retires_et_les_autres_gardes(self):
        gardes = ["gerer_minuteur", "lire_ecran_telephone", "marquer_ecran_telephone",
                  "changer_mode_conversation", "lire_reponses_qcm"]
        outils, table = f.filtrer_catalogue(*_catalogue([*gardes, "planifier_rappel", "explorer_dossier"]))
        self.assertEqual([o["function"]["name"] for o in outils], gardes)
        self.assertEqual(list(table), gardes)

    def test_rouvrir_une_partie_rend_ses_outils(self):
        with mock.patch.dict(f.MASQUAGE, TOUT_OUVERT):
            outils, _ = f.filtrer_catalogue(*_catalogue(["planifier_rappel", "explorer_dossier"]))
            self.assertEqual(len(outils), 2)
            self.assertEqual(f.articles_masques(), set())
            self.assertFalse(f.contenus_recus_masques())

    def test_les_noms_du_serveur_public_existent(self):
        """Une faute de frappe ferait échouer le démarrage du serveur (remove_tool)."""
        source = "".join(
            (RACINE / "core" / nom).read_text(encoding="utf-8")
            for nom in ("serveur_mcp_espace.py", "outils_signalements_espace.py")
        )
        declares = set(re.findall(r'name="(clovis_[a-z_]+)"', source))
        for noms in f.OUTILS_MCP_PUBLIC_PAR_FONCTION.values():
            self.assertTrue(set(noms) <= declares, set(noms) - declares)


class Routes(unittest.TestCase):
    def _client(self, *fonctions):
        app = FastAPI()

        @app.get("/essai", dependencies=[Depends(f.refuser_si_desactive(*fonctions))])
        def essai():
            return {"ok": True}

        return TestClient(app)

    def test_route_masquee_refusee_avec_un_code_traduit(self):
        reponse = self._client("codes").get("/essai")
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(reponse.json()["detail"]["code"], "FONCTION_INDISPONIBLE")
        self.assertIn("FONCTION_INDISPONIBLE", MESSAGES_FR)
        self.assertIn("FONCTION_INDISPONIBLE", MESSAGES_EN)

    def test_route_partagee_ouverte_tant_qu_une_partie_s_en_sert(self):
        with mock.patch.dict(f.MASQUAGE, {"codes": False}):
            self.assertEqual(self._client("codes", "bureau").get("/essai").status_code, 200)

    def test_nom_inconnu_refuse(self):
        with self.assertRaises(KeyError):
            f.est_desactivee("inconnue")


if __name__ == "__main__":
    unittest.main()
