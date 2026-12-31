import sys
from contextlib import contextmanager
from unittest import mock

from core import fichiers_sortis_workspace as sortis

RESULTAT = "Fichier prêt (lien direct, sans archive) : https://s/generations/code/x-a.pdf\nFichier : out/a.pdf, 3 octets."


def _stockage():
    stockage = mock.MagicMock()
    stockage.from_.return_value.get_public_url.return_value = "https://s/generations/"
    stockage.from_.return_value.download.return_value = b"pdf"
    return stockage


@contextmanager
def _bibliotheque(**reglages):
    faux = mock.MagicMock()
    faux.enregistrer_fichier.configure_mock(**reglages)
    with mock.patch.dict(sys.modules, {"core.bibliotheque_fichiers": faux}):
        yield faux.enregistrer_fichier


def test_un_fichier_seul_est_range_comme_une_generation():
    stockage = _stockage()
    with mock.patch.object(sortis, "stockage_r2", stockage), _bibliotheque() as ranger:
        resultat = sortis.ranger("download_files", "out/a.pdf", "u1", RESULTAT)
    # Depuis le 31/12/2026, un document sorti du workspace est contrôlé et le modèle est invité à le regarder.
    assert resultat.startswith(RESULTAT) and "voir_image" in resultat
    stockage.from_.return_value.download.assert_called_once_with("code/x-a.pdf")
    arguments = ranger.call_args.kwargs
    assert (arguments["user_id"], arguments["origine"], arguments["nom_fichier"]) == ("u1", "ia_generee", "a.pdf")


def test_un_echec_est_signale_au_modele():
    with mock.patch.object(sortis, "stockage_r2", _stockage()), _bibliotheque(side_effect=RuntimeError("panne")):
        assert "Attention" in sortis.ranger("download_files", "out/a.pdf", "u1", RESULTAT)


def test_les_autres_actions_ne_changent_rien():
    with _bibliotheque() as ranger:
        sortis.ranger("run_command", "", "u1", RESULTAT)
        sortis.ranger("download_files", "", "u1", RESULTAT)
    ranger.assert_not_called()
