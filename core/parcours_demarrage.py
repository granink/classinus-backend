"""Parcours de démarrage de Classinus (17/12/2026, demande de Bourama).

Après l'inscription (ou à la première connexion d'un compte existant), la personne peut dire
comment l'appeler, ce qu'elle veut faire, puis remplir ses règles et son style. Chaque étape se
saute. Ce module ne s'occupe que de la première partie : écrire le prénom et les usages dans le
fichier de mémoire vous/Profil, le seul que le modèle reçoit d'office (son résumé d'une ligne,
voir core/memoire_eleve.py::construire_bloc_sommaire). Les règles et les styles passent par les
éléments de Configuration existants (core/configuration_etudiant.py), déjà donnés au modèle à
chaque message.

Module sans dépendance réseau : l'accès à la base est celui de core/memoire_eleve.py.
"""

import re

from core import memoire_eleve as me

LONGUEUR_MAX_PRENOM = 60
LONGUEUR_MAX_USAGE = 60
USAGES_MAX = 8
LONGUEUR_MAX_PRECISION = 300

CHEMIN_PROFIL = "vous/Profil"

# Début des lignes et du résumé écrits par le parcours, par langue. Les deux langues sont
# reconnues pour retirer une ancienne réponse même si la personne a changé de langue entre-temps.
_TEXTES = {
    "fr": {"prenom": "Prénom", "usages": "Veut utiliser Classinus pour", "precision": "Précision donnée au démarrage"},
    "en": {"prenom": "First name", "usages": "Wants to use Classinus for", "precision": "Detail given at start"},
}
_RESUME_USAGES = {"fr": "Usages", "en": "Uses"}


def _langue(langue: str | None) -> str:
    return "en" if langue == "en" else "fr"


def _deux_points(langue: str) -> str:
    """Ponctuation de la langue : espace avant les deux points en français, aucune en anglais."""
    return " : " if langue == "fr" else ": "


def _propre(texte: str | None, maximum: int) -> str:
    """Texte d'une ligne : espaces nettoyés, jamais de tiret cadratin ni de double tiret, borné."""
    return me.nettoyer_texte(" ".join((texte or "").split()))[:maximum].strip()


def _prefixes_lignes(*genres: str) -> tuple[str, ...]:
    """Début des lignes d'un ou plusieurs genres (prenom, usages, precision), dans les deux langues."""
    return tuple(f"{t[g]}{sep}".rstrip() for t in _TEXTES.values() for g in genres for sep in (" :", ":"))


_GENRE_RESUME = {
    **{t["prenom"]: "prenom" for t in _TEXTES.values()},
    **{x: "usages" for x in _RESUME_USAGES.values()},
}
_PHRASE_RESUME = re.compile("(" + "|".join(re.escape(x) for x in _GENRE_RESUME) + r") ?: ([^.]*)\.\s*")


def _separer_resume(resume: str) -> tuple[dict[str, str], str]:
    """({genre: texte} des phrases écrites par un parcours précédent, reste du résumé)."""
    trouvees: dict[str, str] = {}
    position = 0
    while True:
        m = _PHRASE_RESUME.match(resume, position)
        if not m:
            break
        trouvees[_GENRE_RESUME[m.group(1)]] = m.group(2).strip()
        position = m.end()
    return trouvees, resume[position:].strip()


def construire_resume(prenom: str, usages: list[str], langue: str, resume_existant: str | None) -> str:
    """Résumé d'une ligne de vous/Profil. Les phrases d'un parcours précédent sont remplacées pour ce
    qui est renseigné maintenant et gardées pour le reste. Ce que le modèle a écrit ensuite est gardé."""
    lg = _langue(langue)
    anciennes, reste = _separer_resume(me.nettoyer_description(resume_existant))
    valeurs = {
        "prenom": prenom.replace(".", "") if prenom else anciennes.get("prenom", ""),
        "usages": ", ".join(u.replace(".", "") for u in usages) if usages else anciennes.get("usages", ""),
    }
    debut = []
    if valeurs["prenom"]:
        debut.append(f"{_TEXTES[lg]['prenom']}{_deux_points(lg)}{valeurs['prenom']}.")
    if valeurs["usages"]:
        debut.append(f"{_RESUME_USAGES[lg]}{_deux_points(lg)}{valeurs['usages']}.")
    return me.nettoyer_description(" ".join(debut + ([reste] if reste else [])))


def construire_lignes(prenom: str, usages: list[str], precision: str, langue: str) -> list[str]:
    lg = _langue(langue)
    t, sep = _TEXTES[lg], _deux_points(lg)
    lignes = []
    if prenom:
        lignes.append(f"{t['prenom']}{sep}{prenom}")
    if usages:
        lignes.append(f"{t['usages']}{sep}{', '.join(usages)}")
    if precision:
        lignes.append(f"{t['precision']}{sep}{precision}")
    return lignes


def enregistrer_profil(user_id: str, prenom: str | None, usages: list[str] | None, precision: str | None, langue: str | None) -> tuple[bool, str]:
    """Écrit (ou met à jour) vous/Profil. Les réponses d'un parcours précédent sont remplacées, tout
    le reste du fichier est gardé. Renvoie (succès, message). Sans aucune réponse, ne fait rien."""
    prenom_propre = _propre(prenom, LONGUEUR_MAX_PRENOM)
    usages_propres = []
    for u in (usages or [])[:USAGES_MAX]:
        propre = _propre(u, LONGUEUR_MAX_USAGE)
        if propre and propre.casefold() not in {x.casefold() for x in usages_propres}:
            usages_propres.append(propre)
    precision_propre = _propre(precision, LONGUEUR_MAX_PRECISION)
    if not (prenom_propre or usages_propres or precision_propre):
        return True, "Rien à enregistrer."

    cible, erreur = me.analyser_chemin(CHEMIN_PROFIL)
    if cible is None:
        return False, erreur or ""
    existant = me.lire_fichier(user_id, cible)
    lignes_existantes = list((existant or {}).get("lignes") or [])
    genres = tuple(g for g, valeur in (("prenom", prenom_propre), ("usages", usages_propres), ("precision", precision_propre)) if valeur)
    a_retirer = [l for l in lignes_existantes if l.startswith(_prefixes_lignes(*genres))]
    lignes, erreur_lignes = me.nettoyer_lignes(construire_lignes(prenom_propre, usages_propres, precision_propre, langue or "fr"))
    if lignes is None:
        return False, erreur_lignes or ""
    resume = construire_resume(prenom_propre, usages_propres, langue or "fr", (existant or {}).get("description"))
    return me.completer_fichier(user_id, cible, lignes, a_retirer, resume)
