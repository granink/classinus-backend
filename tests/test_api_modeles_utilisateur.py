"""Routes /api/modeles (Mes modèles, 21/12/2026) : propriété stricte, un seul modèle par défaut, fichiers rangés et nettoyés."""
import io
import os
import sys
import uuid
from types import SimpleNamespace

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

import docx  # noqa: E402
import pytest  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api import modeles_utilisateur as m  # noqa: E402
from api.auth import utilisateur_courant  # noqa: E402
from core.limitation_debit import limiteur  # noqa: E402


class _Requete:
    def __init__(self, base, op, donnees=None):
        self.base, self.op, self.donnees, self.filtres, self.tri, self.colonnes = base, op, donnees, [], None, None

    def select(self, colonnes="*"):
        self.colonnes = None if colonnes == "*" else colonnes.split(",")
        return self

    def eq(self, col, val):
        self.filtres.append(("eq", col, val)); return self

    def neq(self, col, val):
        self.filtres.append(("neq", col, val)); return self

    def order(self, col, desc=False):
        self.tri = (col, desc); return self

    def limit(self, *_):
        return self

    def _ok(self, ligne):
        return all((ligne.get(c) == v) if o == "eq" else (ligne.get(c) != v) for o, c, v in self.filtres)

    def execute(self):
        lignes = self.base.lignes
        if self.op == "insert":
            ligne = {"id": str(uuid.uuid4()), "par_defaut": False, "usage_auto": False,
                     "created_at": "2026-12-21T10:00:00+00:00", "updated_at": "2026-12-21T10:00:00+00:00", **self.donnees}
            lignes.append(ligne)
            return SimpleNamespace(data=[dict(ligne)])
        cibles = [l for l in lignes if self._ok(l)]
        if self.op == "update":
            for l in cibles:
                l.update(self.donnees)
            return SimpleNamespace(data=[dict(l) for l in cibles])
        if self.op == "delete":
            for l in cibles:
                lignes.remove(l)
            return SimpleNamespace(data=[dict(l) for l in cibles])
        if self.tri:
            cibles.sort(key=lambda l: l[self.tri[0]], reverse=self.tri[1])
        if self.colonnes:
            cibles = [{c: l[c] for c in self.colonnes if c in l} for l in cibles]
        return SimpleNamespace(data=[dict(l) for l in cibles])


class _FauxSupabase:
    def __init__(self):
        self.lignes = []

    def table(self, _nom):
        base = self
        class _T:
            def select(self, *a): return _Requete(base, "select").select(*a)
            def insert(self, d): return _Requete(base, "insert", d)
            def update(self, d): return _Requete(base, "update", d)
            def delete(self): return _Requete(base, "delete")
        return _T()


class _FauxStockage:
    def __init__(self):
        self.objets = {}

    def from_(self, _bucket):
        stock = self
        class _B:
            def upload(self, chemin, contenu, options=None): stock.objets[chemin] = contenu
            def download(self, chemin): return stock.objets[chemin]
            def remove(self, chemins):
                for c in chemins: stock.objets.pop(c, None)
        return _B()


@pytest.fixture
def env(monkeypatch):
    base, stock = _FauxSupabase(), _FauxStockage()
    monkeypatch.setattr(m, "supabase", base)
    monkeypatch.setattr(m, "stockage_r2", stock)
    monkeypatch.setattr(m, "journaliser", lambda **_: None)
    app = FastAPI()
    app.state.limiter = limiteur
    app.include_router(m.router)
    courant = {"id": "u1"}
    app.dependency_overrides[utilisateur_courant] = lambda: SimpleNamespace(id=courant["id"])
    return SimpleNamespace(client=TestClient(app), base=base, stock=stock, courant=courant)


def _docx(texte="Titre") -> bytes:
    d = docx.Document()
    d.add_heading(texte, 1)
    s = io.BytesIO(); d.save(s); return s.getvalue()


def _ajouter(env, nom_fichier="charte.docx", contenu=None, **form):
    return env.client.post("/api/modeles", files={"fichier": (nom_fichier, contenu if contenu is not None else _docx())}, data=form)


def test_sans_compte_401():
    app = FastAPI(); app.state.limiter = limiteur; app.include_router(m.router)
    assert TestClient(app).get("/api/modeles").status_code == 401


def test_ajout_analyse_range_le_fichier_et_ne_montre_pas_le_chemin(env):
    r = _ajouter(env, nom="Charte école")
    assert r.status_code == 201
    corps = r.json()
    assert corps["nom"] == "Charte école" and corps["format"] == "word" and corps["par_defaut"] is False
    assert "chemin_stockage" not in corps
    assert corps["analyse_fichier"]["format"] == "word"
    assert len(env.stock.objets) == 1 and next(iter(env.stock.objets)).startswith("u1/")


def test_nom_par_defaut_est_celui_du_fichier(env):
    assert _ajouter(env, "Mon modèle.docx").json()["nom"] == "Mon modèle"


def test_chemin_dans_le_nom_de_fichier_est_reduit_au_dernier_segment(env):
    assert _ajouter(env, "dossier/../x/charte.docx").json()["nom_fichier"] == "charte.docx"


@pytest.mark.parametrize("nom,contenu,code", [
    ("a.doc", b"x", "MODELE_FORMAT_NON_SUPPORTE"),
    ("a.docx", b"", "FICHIER_VIDE"),
    ("a.docx", b"pas un zip", "MODELE_FICHIER_ILLISIBLE"),
])
def test_ajout_refuse_avec_un_code_type_et_sans_rien_ranger(env, nom, contenu, code):
    r = _ajouter(env, nom, contenu)
    assert r.status_code == 400 and r.json()["detail"]["code"] == code
    assert env.stock.objets == {} and env.base.lignes == []


def test_nom_trop_long_est_refuse(env):
    r = _ajouter(env, nom="x" * 121)
    assert r.status_code == 400 and r.json()["detail"]["code"] == "MODELE_NOM_INVALIDE"


def test_echec_de_la_base_ne_laisse_pas_de_fichier_orphelin(env, monkeypatch):
    def casse(*_):
        raise RuntimeError("base indisponible")
    monkeypatch.setattr(env.base, "table", casse)
    r = _ajouter(env)
    assert r.status_code == 500 and r.json()["detail"]["code"] == "MODELE_STOCKAGE_ECHEC"
    assert env.stock.objets == {}


def test_liste_filtre_par_format_et_isole_les_comptes(env):
    _ajouter(env)
    env.courant["id"] = "u2"
    _ajouter(env, "autre.docx")
    assert len(env.client.get("/api/modeles").json()["modeles"]) == 1
    assert env.client.get("/api/modeles?format=excel").json()["modeles"] == []
    assert "analyse_fichier" not in env.client.get("/api/modeles").json()["modeles"][0]


def test_un_autre_compte_ne_voit_ni_ne_touche_le_modele(env):
    identifiant = _ajouter(env).json()["id"]
    env.courant["id"] = "u2"
    for r in (env.client.get(f"/api/modeles/{identifiant}"), env.client.get(f"/api/modeles/{identifiant}/fichier"),
              env.client.patch(f"/api/modeles/{identifiant}", json={"nom": "x"}), env.client.delete(f"/api/modeles/{identifiant}")):
        assert r.status_code == 404 and r.json()["detail"]["code"] == "MODELE_INTROUVABLE"
    assert len(env.base.lignes) == 1


def test_identifiant_invalide_est_un_404_propre(env):
    assert env.client.get("/api/modeles/pas-un-uuid").status_code == 404


def test_un_seul_modele_par_defaut_par_format(env):
    a, b = _ajouter(env, "a.docx").json()["id"], _ajouter(env, "b.docx").json()["id"]
    assert env.client.patch(f"/api/modeles/{a}", json={"par_defaut": True}).status_code == 200
    assert env.client.patch(f"/api/modeles/{b}", json={"par_defaut": True}).status_code == 200
    etat = {l["id"]: l["par_defaut"] for l in env.base.lignes}
    assert etat == {a: False, b: True}


def test_retirer_le_defaut_coupe_l_usage_auto(env):
    a = _ajouter(env).json()["id"]
    env.client.patch(f"/api/modeles/{a}", json={"par_defaut": True, "usage_auto": True})
    r = env.client.patch(f"/api/modeles/{a}", json={"par_defaut": False})
    assert r.json()["par_defaut"] is False and r.json()["usage_auto"] is False


def test_modification_vide_est_refusee(env):
    a = _ajouter(env).json()["id"]
    r = env.client.patch(f"/api/modeles/{a}", json={})
    assert r.status_code == 400 and r.json()["detail"]["code"] == "AUCUNE_MODIFICATION_FOURNIE"


def test_remplacement_garde_le_format_et_nettoie_l_ancien_fichier(env):
    a = _ajouter(env).json()["id"]
    ancien = next(iter(env.stock.objets))
    r = env.client.put(f"/api/modeles/{a}/fichier", files={"fichier": ("v2.docx", _docx("Nouveau"))})
    assert r.status_code == 200 and r.json()["nom_fichier"] == "v2.docx"
    assert ancien not in env.stock.objets and len(env.stock.objets) == 1
    refus = env.client.put(f"/api/modeles/{a}/fichier", files={"fichier": ("x.xlsx", b"x")})
    assert refus.status_code == 400 and refus.json()["detail"]["code"] == "MODELE_FORMAT_DIFFERENT"


def test_telechargement_rend_les_octets_d_origine(env):
    contenu = _docx()
    a = _ajouter(env, "charte école.docx", contenu).json()["id"]
    r = env.client.get(f"/api/modeles/{a}/fichier")
    assert r.status_code == 200 and r.content == contenu
    assert "UTF-8''charte%20%C3%A9cole.docx" in r.headers["content-disposition"]


def test_suppression_retire_la_ligne_et_le_fichier(env):
    a = _ajouter(env).json()["id"]
    assert env.client.delete(f"/api/modeles/{a}").json() == {"ok": True}
    assert env.base.lignes == [] and env.stock.objets == {}
