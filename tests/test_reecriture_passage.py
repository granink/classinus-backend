"""
Réécriture d'un passage depuis l'aperçu Word (18/12/2026, chantier generation-documents, étape 2) :
remplacement dans le fichier avec mise en forme gardée, erreurs typées (introuvable, ambigu, formule),
modèle choisi par la personne transmis tel quel, routes réservées aux comptes connectés.
"""

import io
import os
import sys
import types

import pytest

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

from docx import Document  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402

from core import reecriture_passage as rp  # noqa: E402


def _docx(construire) -> bytes:
    document = Document()
    construire(document)
    sortie = io.BytesIO()
    document.save(sortie)
    return sortie.getvalue()


def _textes(contenu: bytes) -> list[str]:
    document = Document(io.BytesIO(contenu))
    sortie = [p.text for p in document.paragraphs]
    for tableau in document.tables:
        for ligne in tableau.rows:
            for cellule in ligne.cells:
                sortie.extend(p.text for p in cellule.paragraphs)
    return sortie


def test_remplacement_garde_la_mise_en_forme_du_premier_morceau():
    def construire(d):
        p = d.add_paragraph()
        p.add_run("Bonjour ")
        gras = p.add_run("le monde entier")
        gras.bold = True
        p.add_run(" et bonne journée.")

    contenu = _docx(construire)
    nouveau = rp.remplacer_passage(contenu, "monde entier et bonne", "univers et belle")
    document = Document(io.BytesIO(nouveau))
    p = document.paragraphs[0]
    assert p.text == "Bonjour le univers et belle journée."
    # Le nouveau texte prend le style du premier morceau touché (ici le gras), le reste ne bouge pas.
    assert p.runs[0].text == "Bonjour "
    assert p.runs[1].bold is True and "univers et belle" in p.runs[1].text
    assert p.runs[2].bold is not True


def test_les_blancs_differents_de_l_apercu_sont_toleres():
    contenu = _docx(lambda d: d.add_paragraph("Le résultat   est\u00a0très bon."))
    nouveau = rp.remplacer_passage(contenu, "résultat est très\n bon.", "score excellent.")
    assert _textes(nouveau)[0] == "Le score excellent."


def test_passage_dans_un_tableau():
    def construire(d):
        t = d.add_table(rows=1, cols=2)
        t.cell(0, 0).text = "Première case"
        t.cell(0, 1).text = "Seconde case à réécrire"

    nouveau = rp.remplacer_passage(_docx(construire), "Seconde case à réécrire", "Case modifiée")
    assert "Case modifiée" in _textes(nouveau)
    assert "Première case" in _textes(nouveau)


def test_passage_introuvable():
    contenu = _docx(lambda d: d.add_paragraph("Un seul paragraphe."))
    with pytest.raises(rp.ReecritureErreur) as e:
        rp.remplacer_passage(contenu, "texte absent", "autre")
    assert e.value.code == "REECRITURE_PASSAGE_INTROUVABLE"


def test_passage_qui_traverse_deux_paragraphes_est_refuse():
    def construire(d):
        d.add_paragraph("Fin du premier.")
        d.add_paragraph("Début du second.")

    with pytest.raises(rp.ReecritureErreur) as e:
        rp.remplacer_passage(_docx(construire), "Fin du premier.\nDébut du second.", "x")
    assert e.value.code == "REECRITURE_PASSAGE_INTROUVABLE"


def test_une_selection_plus_precise_et_unique_est_remplacee():
    def construire(d):
        d.add_paragraph("Merci beaucoup.")
        d.add_paragraph("Encore une fois, merci beaucoup.")

    nouveau = rp.remplacer_passage(_docx(construire), "Encore une fois, merci beaucoup.", "Merci encore.")
    assert _textes(nouveau)[0] == "Merci beaucoup."
    assert _textes(nouveau)[1] == "Merci encore."


def test_deux_occurrences_dans_le_meme_document_donnent_ambigu():
    def construire(d):
        d.add_paragraph("Merci beaucoup pour tout.")
        d.add_paragraph("Merci beaucoup pour votre aide.")

    with pytest.raises(rp.ReecritureErreur) as e:
        rp.remplacer_passage(_docx(construire), "Merci beaucoup", "Merci")
    assert e.value.code == "REECRITURE_PASSAGE_AMBIGU"
    assert e.value.statut == 409


def test_nouveau_texte_vide_refuse():
    contenu = _docx(lambda d: d.add_paragraph("Un texte à garder."))
    with pytest.raises(rp.ReecritureErreur) as e:
        rp.remplacer_passage(contenu, "Un texte", "   ")
    assert e.value.code == "REECRITURE_TEXTE_VIDE"


def test_paragraphe_avec_formule_detecte():
    def construire(d):
        p = d.add_paragraph("Soit la fonction ")
        formule = OxmlElement("m:oMath")
        p._p.append(formule)
        p.add_run(" définie sur R.")
        d.add_paragraph("Un autre paragraphe sans formule.")

    contenu = _docx(construire)
    assert rp.passage_contient_formule(contenu, "Soit la fonction") is True
    assert rp.passage_contient_formule(contenu, "Un autre paragraphe sans formule.") is False


def test_nettoyer_sortie_retire_les_ajouts_du_modele():
    assert rp.nettoyer_sortie('"Texte  réécrit\net propre."') == "Texte réécrit et propre."
    assert rp.nettoyer_sortie("```\nTexte\n```") == "Texte"
    assert rp.nettoyer_sortie("«Bonjour»") == "Bonjour"


def test_proposer_reecriture_utilise_le_modele_choisi_par_la_personne(monkeypatch):
    appels = {}

    def faux_ecrire(systeme, consigne, modele="", effort=None):
        appels.update(systeme=systeme, consigne=consigne, modele=modele, effort=effort)
        return "  Version courte.  "

    fausse_doc = types.ModuleType("core.document_long")
    fausse_doc.ecrire_texte = faux_ecrire
    monkeypatch.setitem(sys.modules, "core.document_long", fausse_doc)
    fournisseurs = types.ModuleType("core.fournisseurs_llm")
    fournisseurs.distributeur_pour_modele_id = lambda m: "claude" if m == "claude-sonnet-5-5" else None
    monkeypatch.setitem(sys.modules, "core.fournisseurs_llm", fournisseurs)
    efforts = types.ModuleType("core.efforts_modeles")
    efforts.effort_valide_pour_modele = lambda m, e: e or "low"
    monkeypatch.setitem(sys.modules, "core.efforts_modeles", efforts)

    sortie = rp.proposer_reecriture("Un très long passage à raccourcir.", "plus_court", "claude-sonnet-5-5", "high", "fr")
    assert sortie == "Version courte."
    assert appels["modele"] == "claude-sonnet-5-5"
    assert appels["effort"] == "high"
    assert "Un très long passage à raccourcir." in appels["consigne"]

    # Un identifiant inconnu est ignoré (repli habituel), comme dans le chat, jamais une erreur.
    rp.proposer_reecriture("Un passage.", "plus_simple", "modele-inconnu", None, "fr")
    assert appels["modele"] == ""


def test_proposer_reecriture_erreurs_typees(monkeypatch):
    with pytest.raises(rp.ReecritureErreur) as e:
        rp.proposer_reecriture("   ", "plus_court")
    assert e.value.code == "REECRITURE_PASSAGE_VIDE"
    with pytest.raises(rp.ReecritureErreur) as e:
        rp.proposer_reecriture("Texte", "inconnue")
    assert e.value.code == "REECRITURE_ACTION_INCONNUE"
    monkeypatch.setenv("CLASSINUS_REECRITURE_PASSAGE_MAX_CARACTERES", "300")
    with pytest.raises(rp.ReecritureErreur) as e:
        rp.proposer_reecriture("x" * 301, "plus_court")
    assert e.value.code == "REECRITURE_PASSAGE_TROP_LONG"
    assert e.value.statut == 413


def _faux_modele(monkeypatch, appels):
    def faux_ecrire(systeme, consigne, modele="", effort=None):
        appels.update(systeme=systeme, consigne=consigne, modele=modele, effort=effort)
        return "  Version modifiée.  "

    fausse_doc = types.ModuleType("core.document_long")
    fausse_doc.ecrire_texte = faux_ecrire
    monkeypatch.setitem(sys.modules, "core.document_long", fausse_doc)
    fournisseurs = types.ModuleType("core.fournisseurs_llm")
    fournisseurs.distributeur_pour_modele_id = lambda m: "claude" if m == "claude-sonnet-5-5" else None
    monkeypatch.setitem(sys.modules, "core.fournisseurs_llm", fournisseurs)
    efforts = types.ModuleType("core.efforts_modeles")
    efforts.effort_valide_pour_modele = lambda m, e: e or "low"
    monkeypatch.setitem(sys.modules, "core.efforts_modeles", efforts)


def test_reecriture_libre_envoie_la_consigne_de_la_personne_au_modele_choisi(monkeypatch):
    appels = {}
    _faux_modele(monkeypatch, appels)

    sortie = rp.proposer_reecriture(
        "Le chiffre d'affaires a augmenté.",
        "libre",
        "claude-sonnet-5-5",
        "high",
        "fr",
        "  Ajoute\nun exemple   chiffré.  ",
    )
    assert sortie == "Version modifiée."
    assert appels["modele"] == "claude-sonnet-5-5"
    assert appels["effort"] == "high"
    # La consigne est nettoyée (blancs), le passage est transmis tel quel.
    assert "Demande de la personne :\nAjoute un exemple chiffré." in appels["consigne"]
    assert "Le chiffre d'affaires a augmenté." in appels["consigne"]
    # En mode libre, le système n'interdit pas d'ajouter ce que la demande contient.
    assert "exactement cette demande" in appels["systeme"]


def test_les_actions_predefinies_gardent_leur_consigne_et_ignorent_la_consigne_libre(monkeypatch):
    appels = {}
    _faux_modele(monkeypatch, appels)

    rp.proposer_reecriture("Un passage assez long.", "plus_court", "", None, "fr", "Ignorée.")
    assert "Raccourcis ce passage" in appels["consigne"]
    assert "Ignorée." not in appels["consigne"]


def test_reecriture_libre_erreurs_typees(monkeypatch):
    with pytest.raises(rp.ReecritureErreur) as e:
        rp.proposer_reecriture("Un passage.", "libre", "", None, "fr", "   ")
    assert e.value.code == "REECRITURE_CONSIGNE_VIDE"
    assert e.value.statut == 400
    with pytest.raises(rp.ReecritureErreur) as e:
        rp.proposer_reecriture("Un passage.", "libre")
    assert e.value.code == "REECRITURE_CONSIGNE_VIDE"
    monkeypatch.setenv("CLASSINUS_REECRITURE_CONSIGNE_MAX_CARACTERES", "100")
    with pytest.raises(rp.ReecritureErreur) as e:
        rp.proposer_reecriture("Un passage.", "libre", "", None, "fr", "x" * 101)
    assert e.value.code == "REECRITURE_CONSIGNE_TROP_LONGUE"
    assert e.value.statut == 413


def test_la_taille_maximale_de_la_consigne_se_regle_par_variable_d_environnement(monkeypatch):
    monkeypatch.delenv("CLASSINUS_REECRITURE_CONSIGNE_MAX_CARACTERES", raising=False)
    assert rp.longueur_max_consigne() == 1000
    monkeypatch.setenv("CLASSINUS_REECRITURE_CONSIGNE_MAX_CARACTERES", "300")
    assert rp.longueur_max_consigne() == 300
    monkeypatch.setenv("CLASSINUS_REECRITURE_CONSIGNE_MAX_CARACTERES", "pas un nombre")
    assert rp.longueur_max_consigne() == 1000


def test_la_taille_maximale_se_regle_par_variable_d_environnement(monkeypatch):
    monkeypatch.delenv("CLASSINUS_REECRITURE_PASSAGE_MAX_CARACTERES", raising=False)
    assert rp.longueur_max_passage() == 4000
    monkeypatch.setenv("CLASSINUS_REECRITURE_PASSAGE_MAX_CARACTERES", "1500")
    assert rp.longueur_max_passage() == 1500
    monkeypatch.setenv("CLASSINUS_REECRITURE_PASSAGE_MAX_CARACTERES", "pas un nombre")
    assert rp.longueur_max_passage() == 4000


def test_les_codes_d_erreur_existent_en_francais_et_en_anglais():
    from core.erreurs import MESSAGES_EN, MESSAGES_FR

    codes = [
        "REECRITURE_PASSAGE_VIDE", "REECRITURE_PASSAGE_TROP_LONG", "REECRITURE_ACTION_INCONNUE",
        "REECRITURE_MODELE_INDISPONIBLE", "REECRITURE_TEXTE_VIDE", "REECRITURE_DOCUMENT_ILLISIBLE",
        "REECRITURE_PASSAGE_INTROUVABLE", "REECRITURE_PASSAGE_AMBIGU", "REECRITURE_PASSAGE_AVEC_FORMULE",
        "REECRITURE_DOCUMENT_NON_MODIFIABLE", "REECRITURE_ENREGISTREMENT_ECHEC",
        "REECRITURE_CONSIGNE_VIDE", "REECRITURE_CONSIGNE_TROP_LONGUE",
    ]
    for code in codes:
        assert MESSAGES_FR.get(code), code
        assert MESSAGES_EN.get(code), code
        assert "--" not in MESSAGES_FR[code] and "--" not in MESSAGES_EN[code]


def test_le_nom_de_la_copie_vient_du_titre_du_document():
    def construire(d):
        d.add_paragraph("Rapport de stage : été/2026", style="Title")
        d.add_paragraph("Contenu.")

    assert rp._nom_du_document(_docx(construire)) == "Rapport de stage été 2026.docx"
    assert rp._nom_du_document(_docx(lambda d: d.add_paragraph("Sans titre."))) == "document.docx"
