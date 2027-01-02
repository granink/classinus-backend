from core.document_long_verification import calculs_faux


def test_calcul_faux_detecte():
    assert calculs_faux("Total : 3 250 + 600 + 1 500 = 4 750 dinars.")[0][1] == "5350"
    assert calculs_faux("**1 200 DT** × 3 = **3 000 DT**")


def test_calculs_justes_ou_partiels_ignores():
    for texte in ("3 250 + 600 + 1 500 = 5 350", "100 / 3 = 33,33", "2 + 3 × 4 = 14", "(2 + 3) × 4 = 20",
                  "x^2 + 1 = 5", "Période 2025-2026 = exercice", "10 + 5 = 15 %", "2 + 2 = 4 × 1"):
        assert not calculs_faux(texte), texte
