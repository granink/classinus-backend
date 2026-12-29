"""Un fournisseur à liste fermée (Figma) répond 403 à l'enregistrement automatique."""
from connexions.mcp_application import enregistrement_refuse


class _Erreur(Exception):
    def __init__(self, code):
        self.response = type("Reponse", (), {"status_code": code})()


def test_refus_reconnu():
    assert enregistrement_refuse(_Erreur(403))
    assert enregistrement_refuse(_Erreur(401))


def test_autre_erreur_non_confondue():
    assert not enregistrement_refuse(_Erreur(500))
    assert not enregistrement_refuse(ValueError("panne"))
