# Copyright (c) 2026 Bourama. All rights reserved. See LICENSE.
"""Adresses signées des photos du chat (core/adresses_protegees.py)."""
import json
import time
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

from core import adresses_protegees as ap

A = "11111111-1111-1111-1111-111111111111"
B = "22222222-2222-2222-2222-222222222222"
URL_A = f"https://x.test/fichiers/r2/images-publiques/chat/{A}/aa.jpg"
URL_B = f"https://x.test/fichiers/r2/images-publiques/chat/{B}/bb.jpg"


@pytest.fixture
def active(monkeypatch):
    monkeypatch.setattr(ap, "active", lambda: True)


def _parties(url):
    u = urlparse(url)
    q = parse_qs(u.query)
    return u.path.split("/images-publiques/chat/")[1], q.get("exp", [None])[0], q.get("sig", [None])[0]


def test_signature_du_proprietaire_seulement(active):
    signee = ap.signer_texte(URL_A, A)
    assert ap.signature_valide(*_parties(signee))
    assert int(_parties(signee)[1]) - time.time() > 86400 - 5
    assert ap.signer_texte(URL_B, A) == URL_B
    assert ap.signer_texte(URL_A, None) == URL_A
    assert ap.signer_texte(signee, A) == signee
    assert ap.sans_signature(signee) == URL_A


def test_signature_refusee(active):
    chemin, expire, signature = _parties(ap.signer_texte(URL_A, A))
    assert not ap.signature_valide(chemin, expire, "0" * 32)
    assert not ap.signature_valide(chemin, "1", signature)
    assert not ap.signature_valide(chemin, None, None)
    assert not ap.signature_valide(f"{B}/bb.jpg", expire, signature)


def test_eteinte_rien_ne_change(monkeypatch):
    monkeypatch.setattr(ap, "active", lambda: False)
    assert ap.signer_texte(URL_A, A) == URL_A
    assert ap.pour_lecture_interne(URL_A) == URL_A


def test_middleware_entree_sortie_et_flux(active):
    app = FastAPI()
    app.add_middleware(ap.MiddlewareAdressesProtegees)
    recu = {}

    @app.post("/echo")
    def echo(corps: dict):
        recu.update(corps)
        ap.noter_personne(A)
        return {"a": corps["url"], "b": URL_B}

    @app.get("/flux")
    async def flux():
        ap.noter_personne(A)

        async def parts():
            yield f"data: {json.dumps({'texte': URL_A})}\n\n"

        return StreamingResponse(parts(), media_type="text/event-stream")

    client = TestClient(app)
    reponse = client.post("/echo", json={"url": URL_A + "?exp=1&sig=ab"})
    assert recu["url"] == URL_A
    assert reponse.json()["b"] == URL_B
    assert ap.signature_valide(*_parties(reponse.json()["a"]))
    assert "?exp=" in client.get("/flux").text
