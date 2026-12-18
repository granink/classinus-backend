"""
Test du parcours de démarrage (17/12/2026, demande de Bourama) : écriture du prénom et des usages
dans vous/Profil, remplacement d'une ancienne réponse sans toucher au reste du fichier, deux langues,
et rien d'écrit quand la personne a tout passé. Même convention que test_outils_memoire_eleve.py : la
base est une fausse table en mémoire.
"""

import asyncio
import sys
from unittest.mock import patch

sys.path.append("core")

import core.memoire_eleve as me  # noqa: E402
import core.parcours_demarrage as pd  # noqa: E402
from test_outils_memoire_eleve import _FauxSupabase  # noqa: E402


def _profil(faux, user_id="u1"):
    for ligne in faux.fichiers(user_id):
        if ligne["rubrique"] == "vous" and ligne["nom_cle"] == "profil":
            return ligne
    return None


async def cas_resume_et_lignes():
    assert pd.construire_resume("Paul", ["étudier", "coder"], "fr", None) == "Prénom : Paul. Usages : étudier, coder."
    assert pd.construire_resume("Paul", [], "en", None) == "First name: Paul."
    # Un résumé du modèle écrit après le parcours est gardé, l'ancien prénom est remplacé.
    assert pd.construire_resume("Paul", [], "fr", "Prénom : Anne. Étudiant en prépa") == "Prénom : Paul. Étudiant en prépa"
    # Une réponse sautée ne fait pas perdre celle d'avant.
    assert pd.construire_resume("", ["coder"], "fr", "Prénom : Anne. Note") == "Prénom : Anne. Usages : coder. Note"
    assert pd.construire_lignes("Paul", ["a", "b"], "Un concours", "fr") == [
        "Prénom : Paul", "Veut utiliser Classinus pour : a, b", "Précision donnée au démarrage : Un concours",
    ]
    print("OK : résumé et lignes, deux langues, ancien prénom remplacé, reste du résumé gardé")


async def cas_ecriture_complete():
    faux = _FauxSupabase()
    with patch.object(me, "_supabase_memoire", faux):
        ok, msg = pd.enregistrer_profil("u1", "  Paul ", ["étudier", "Étudier", "coder"], "Je prépare un concours", "fr")
        assert ok, msg
        ligne = _profil(faux)
        assert ligne["description"] == "Prénom : Paul. Usages : étudier, coder.", ligne["description"]
        assert ligne["lignes"][0] == "Prénom : Paul" and len(ligne["lignes"]) == 3, ligne["lignes"]
    print("OK : vous/Profil créé avec le prénom dans le résumé, usages sans doublon")


async def cas_remplacement_sans_toucher_le_reste():
    faux = _FauxSupabase()
    with patch.object(me, "_supabase_memoire", faux):
        pd.enregistrer_profil("u1", "Anne", ["étudier"], None, "fr")
        # Le modèle ajoute un fait puis complète le résumé.
        cible, _ = me.analyser_chemin("vous/Profil")
        me.completer_fichier("u1", cible, ["Prépare le concours Mines"], [], "Prénom : Anne. Usages : étudier. Prépare un concours")
        ok, msg = pd.enregistrer_profil("u1", "Paul", [], None, "fr")
        assert ok, msg
        ligne = _profil(faux)
        assert ligne["lignes"].count("Prénom : Paul") == 1 and "Prénom : Anne" not in ligne["lignes"], ligne["lignes"]
        assert "Prépare le concours Mines" in ligne["lignes"] and any(l.startswith("Veut utiliser") for l in ligne["lignes"]), ligne["lignes"]
        assert ligne["description"] == "Prénom : Paul. Usages : étudier. Prépare un concours", ligne["description"]
    print("OK : un nouveau prénom remplace l'ancien, les faits du modèle et les usages sont gardés")


async def cas_changement_de_langue():
    faux = _FauxSupabase()
    with patch.object(me, "_supabase_memoire", faux):
        pd.enregistrer_profil("u1", "Anne", [], None, "fr")
        pd.enregistrer_profil("u1", "Anne", [], None, "en")
        ligne = _profil(faux)
        assert ligne["lignes"] == ["First name: Anne"], ligne["lignes"]
        assert ligne["description"] == "First name: Anne.", ligne["description"]
    print("OK : changer de langue remplace la ligne au lieu de la doubler")


async def cas_rien_a_ecrire_et_isolation():
    faux = _FauxSupabase()
    with patch.object(me, "_supabase_memoire", faux):
        assert pd.enregistrer_profil("u1", "  ", [], "", "fr") == (True, "Rien à enregistrer.")
        assert faux.fichiers() == []
        pd.enregistrer_profil("u1", "Paul", [], None, "fr")
        pd.enregistrer_profil("u2", "Léa", [], None, "fr")
        assert _profil(faux, "u1")["lignes"] == ["Prénom : Paul"] and _profil(faux, "u2")["lignes"] == ["Prénom : Léa"]
    print("OK : aucune réponse, rien d'écrit ; deux comptes ne se mélangent pas")


async def cas_aucun_tiret_long():
    texte = pd.construire_resume("Paul", ["a " + chr(0x2014) + " b", "c -- d"], "fr", None)
    assert chr(0x2014) not in texte and "--" not in texte, texte
    print("OK : ni tiret cadratin ni double tiret dans ce qui est écrit")


async def principal():
    for cas in (cas_resume_et_lignes, cas_ecriture_complete, cas_remplacement_sans_toucher_le_reste, cas_changement_de_langue, cas_rien_a_ecrire_et_isolation, cas_aucun_tiret_long):
        await cas()
    print("Tous les cas du parcours de démarrage passent.")


if __name__ == "__main__":
    asyncio.run(principal())
