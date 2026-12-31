"""Outil externe voir_rendu_document et phrase de relecture selon l'origine de l'appel."""

import asyncio
import io

from PIL import Image as ImagePIL

from core import origine_appel
from core import outils_voir_rendu_espace as voir_espace
from core.outils_generation_documents import _regarder_le_rendu
from core.serveur_mcp_espace import mcp_espace


def _pdf_deux_pages() -> bytes:
    pages = [ImagePIL.new("RGB", (200, 300), "white") for _ in range(2)]
    sortie = io.BytesIO()
    pages[0].save(sortie, "PDF", save_all=True, append_images=pages[1:])
    return sortie.getvalue()


def test_outil_present_en_externe():
    noms = [t.name for t in asyncio.run(mcp_espace.list_tools())]
    assert "voir_rendu_document" in noms


def test_rendu_de_la_page_demandee(monkeypatch):
    monkeypatch.setattr(voir_espace._voir, "retrouver_document", lambda url, uid: ("essai.pdf", _pdf_deux_pages()))
    jpeg, legende = voir_espace._rendu("https://exemple.invalid/essai.pdf", "u1", 2)
    assert jpeg[:2] == b"\xff\xd8"
    assert legende == "Page 2 sur 2."


def test_phrase_de_relecture_selon_l_origine():
    assert "gerer_execution_code" in _regarder_le_rendu("u", "word")
    jeton = origine_appel.appel_externe.set(True)
    try:
        phrase = _regarder_le_rendu("u", "word")
    finally:
        origine_appel.appel_externe.reset(jeton)
    assert "voir_rendu_document" in phrase
    assert "gerer_execution_code" not in phrase


def test_la_couverture_dessinee_est_toujours_a_regarder():
    assert "diapositive 1" in _regarder_le_rendu("u", "powerpoint", couverture_dessinee=True)
    assert "couverture_dessin" not in _regarder_le_rendu("u", "powerpoint")
