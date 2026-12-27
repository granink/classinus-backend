# Copyright (c) 2026 Bourama. All rights reserved. See LICENSE.
"""Le verrou du workspace ne doit ni survivre à un serveur coupé, ni refuser une action qui peut attendre."""

import unittest
from unittest.mock import MagicMock, patch

from core import verrou_workspace

_OCCUPE = {"allowed": False, "reason": "busy"}
_LIBRE = {"allowed": True, "event_id": "evenement"}


class VerrouWorkspaceTests(unittest.TestCase):
    def test_une_action_attend_son_tour(self):
        rpc = MagicMock(side_effect=[_OCCUPE, _OCCUPE, _LIBRE])
        with patch.object(verrou_workspace.time, "sleep"):
            self.assertEqual(verrou_workspace.reserver(rpc, {}), _LIBRE)
        self.assertEqual(rpc.call_count, 3)

    def test_l_attente_a_une_limite(self):
        rpc = MagicMock(return_value=_OCCUPE)
        with patch.object(verrou_workspace, "ATTENTE_MAX_S", 0):
            self.assertEqual(verrou_workspace.reserver(rpc, {}), _OCCUPE)
        self.assertEqual(rpc.call_count, 1)

    def test_un_autre_refus_ne_fait_pas_attendre(self):
        rpc = MagicMock(return_value={"allowed": False, "reason": "daily_limit"})
        verrou_workspace.reserver(rpc, {})
        self.assertEqual(rpc.call_count, 1)

    def test_une_coupure_laisse_passer_l_action_suivante(self):
        self.assertGreater(verrou_workspace.ATTENTE_MAX_S, verrou_workspace.BAIL_S)
        self.assertGreater(verrou_workspace.BAIL_S, 2 * verrou_workspace.RENOUVELLEMENT_S)

    def test_le_bail_est_pose_sur_la_seule_action_en_cours(self):
        client = MagicMock()
        with patch.object(verrou_workspace.threading, "Thread") as fil:
            fini = verrou_workspace.maintenir(client, "u", "c", "evenement", {})
        with patch.object(fini, "wait", side_effect=lambda _s: fini.set()):
            fil.call_args.kwargs["target"]()
        table = client.return_value.table
        table.assert_called_once_with("execution_code_sessions")
        requete = table.return_value.update.return_value
        requete.eq.assert_called_once_with("user_id", "u")
        requete.eq.return_value.eq.return_value.eq.assert_called_once_with("pending_event_id", "evenement")

    def test_sans_action_reservee_aucun_bail(self):
        with patch.object(verrou_workspace.threading, "Thread") as fil:
            verrou_workspace.maintenir(MagicMock(), "u", "c", None, {})
        fil.assert_not_called()


if __name__ == "__main__":
    unittest.main()
