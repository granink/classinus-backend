"""Les matrices et les systèmes sont dessinés dans le PDF, pas laissés en LaTeX."""

from core.formules_vectorielles import png_de_formule
from core.generation_pdf_riche import _balise_formule

THEME = {"couleur_texte": "222222"}


def test_matrice_et_systeme_dessines():
    for latex in (
        r"A=\begin{pmatrix}1&2\\3&4\end{pmatrix}",
        r"f(x)=\begin{cases}x & x>0\\-x & x\le 0\end{cases}",
    ):
        rendu = {"formules": 0, "avertissements": []}
        balise = _balise_formule(latex, 15, THEME, rendu, True)
        assert "data:image/svg+xml" in balise
        assert rendu["avertissements"] == []


def test_matrice_en_image_pour_powerpoint():
    png, largeur, hauteur = png_de_formule(r"\begin{pmatrix}1&2\\3&4\end{pmatrix}", 24, "222222")
    assert png.startswith(b"\x89PNG") and largeur > 0 and hauteur > 0
