"""
Rotation de plusieurs cles OpenRouter (12/12/2026, demande de Bourama).

Les cles se posent dans le serveur sous un schema de nom : OPENROUTER_API_KEY_1, OPENROUTER_API_KEY_2,
et ainsi de suite, autant qu'on veut. Ajouter ou retirer une cle ne demande aucun changement de code :
les variables sont relues a chaque appel. L'ancienne variable sans numero (OPENROUTER_API_KEY) reste
acceptee et passe en premier.

Fonctionnement :
  1. On utilise la premiere cle qui n'est pas ecartee, dans l'ordre des numeros.
  2. Quand OpenRouter refuse l'appel a cause de la cle (limite du compte atteinte, credits epuises,
     cle invalide), elle est ecartee et plus jamais essayee tant qu'elle n'est pas remise en jeu. On passe
     a la suivante.
  3. Une cle ecartee revient quand sa limite se reinitialise (instant annonce par OpenRouter, sinon le
     prochain 00:00 UTC, heure a laquelle OpenRouter remet a zero ses limites gratuites du jour). Une cle
     invalide (401) reste ecartee jusqu'au redemarrage du serveur.
  4. Quand toutes les cles sont ecartees, ToutesLesClesEpuisees est levee : l'appelant bascule sur un autre
     modele (voir api/chat.py).

Un refus qui ne vient pas de la cle (modele gratuit sature chez son fournisseur, par exemple) n'ecarte
rien : seul un refus de la plateforme OpenRouter elle-meme compte. L'etat vit en memoire du processus,
sans stockage partage (choix de Bourama) : un redemarrage remet toutes les cles en jeu.
"""

import logging
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone

# Instant de remise en jeu d'une cle qui ne reviendra pas toute seule (cle invalide).
JAMAIS = float("inf")
# Un instant de remise a zero annonce par OpenRouter n'est cru que s'il tombe dans les deux jours.
HORIZON_REMISE_A_ZERO_SECONDES = 2 * 24 * 3600


class ToutesLesClesEpuisees(RuntimeError):
    """Aucune cle OpenRouter utilisable pour le moment : toutes sont ecartees, ou aucune n'est posee."""

    # Marque lue par main.py et api/chat.py (voir erreur_cles_epuisees) : ces modules la reconnaissent sans
    # importer la classe, car core/ est importe tantot sous le nom "core.x", tantot sous le nom "x", ce
    # qui donnerait deux classes differentes pour la meme erreur.
    epuisement_des_cles = True


def erreur_cles_epuisees(erreur):
    """True si l'erreur dit que toutes les cles OpenRouter sont epuisees."""
    return bool(getattr(erreur, "epuisement_des_cles", False))


_verrou = threading.Lock()
# cle -> instant (secondes depuis 1970) de sa remise en jeu.
_ecartees = {}


def reinitialiser():
    """Remet toutes les cles en jeu (tests)."""
    with _verrou:
        _ecartees.clear()


def cles_configurees(variable_base, lire=None, environnement=None):
    """
    Cles posees dans le serveur, dans l'ordre d'utilisation : la variable sans numero d'abord, puis
    variable_base_1, variable_base_2... triees par numero (les trous ne genent pas), sans doublon.

    lire : fonction qui lit la variable sans numero (par defaut l'environnement). environnement : ce que
    l'on parcourt pour trouver les variables numerotees (par defaut os.environ).
    """
    lire = lire or os.environ.get
    environnement = os.environ if environnement is None else environnement
    motif = re.compile(rf"^{re.escape(variable_base)}_(\d+)$")
    numerotees = []
    for nom, valeur in list(environnement.items()):
        trouve = motif.match(nom)
        if trouve and valeur and valeur.strip():
            numerotees.append((int(trouve.group(1)), valeur.strip()))
    numerotees.sort()
    cles = []
    for cle in [lire(variable_base)] + [valeur for _, valeur in numerotees]:
        cle = (cle or "").strip()
        if cle and cle not in cles:
            cles.append(cle)
    return cles


def prochaine_cle(variable_base, lire=None, maintenant=None):
    """
    (cle, rang) de la premiere cle utilisable, le rang etant sa place (a partir de 1) parmi les cles
    posees, pour les journaux. None si aucune cle n'est posee. Leve ToutesLesClesEpuisees si toutes sont
    ecartees.
    """
    cles = cles_configurees(variable_base, lire)
    if not cles:
        return None
    instant = time.time() if maintenant is None else maintenant
    with _verrou:
        for rang, cle in enumerate(cles, start=1):
            retour = _ecartees.get(cle)
            if retour is not None and retour <= instant:
                del _ecartees[cle]
                retour = None
            if retour is None:
                return cle, rang
    raise ToutesLesClesEpuisees(f"les {len(cles)} cles OpenRouter sont toutes ecartees")


def ecarter(cle, jusqu_a):
    """Ecarte une cle jusqu'a l'instant donne (secondes depuis 1970, ou JAMAIS)."""
    with _verrou:
        _ecartees[cle] = jusqu_a


def prochain_minuit_utc(instant):
    """Instant du prochain 00:00 UTC apres l'instant donne."""
    jour = datetime.fromtimestamp(instant, tz=timezone.utc).date() + timedelta(days=1)
    return datetime(jour.year, jour.month, jour.day, tzinfo=timezone.utc).timestamp()


def _corps_de_l_erreur(erreur):
    corps = getattr(erreur, "body", None)
    if not isinstance(corps, dict):
        return {}
    interne = corps.get("error")
    return interne if isinstance(interne, dict) else corps


def _entetes_de_l_erreur(erreur, corps):
    """En-tetes en minuscules : ceux de la reponse HTTP, completes par ceux que OpenRouter recopie dans metadata."""
    entetes = {}
    brut = getattr(getattr(erreur, "response", None), "headers", None)
    if brut is not None:
        try:
            entetes.update({str(nom).lower(): valeur for nom, valeur in brut.items()})
        except Exception:
            pass
    metadata = corps.get("metadata")
    if isinstance(metadata, dict) and isinstance(metadata.get("headers"), dict):
        entetes.update({str(nom).lower(): valeur for nom, valeur in metadata["headers"].items()})
    return entetes


def _remise_a_zero_annoncee(valeur, instant):
    """Instant de remise a zero lu dans X-RateLimit-Reset (secondes ou millisecondes depuis 1970), ou None."""
    try:
        nombre = float(valeur)
    except (TypeError, ValueError):
        return None
    if nombre > 1e12:
        nombre /= 1000.0
    if instant < nombre <= instant + HORIZON_REMISE_A_ZERO_SECONDES:
        return nombre + 1
    return None


def refus_de_la_cle(erreur, maintenant=None):
    """
    None si l'erreur ne vient pas de la cle elle-meme. Sinon l'instant de sa remise en jeu.

    Compte comme refus de la cle (documentation OpenRouter, limites et erreurs) :
      - 429 de la plateforme : limite du compte atteinte. Elle porte les en-tetes X-RateLimit-*. Une 429
        d'un fournisseur amont (modele gratuit sature) n'a pas ces en-tetes et ne compte pas.
      - 402 : credits epuises ou plafond de la cle atteint. Le budget "en vol" est passager et ne compte pas.
      - 401 : cle invalide ou desactivee.
    """
    instant = time.time() if maintenant is None else maintenant
    statut = getattr(erreur, "status_code", None)
    if statut == 401:
        return JAMAIS
    corps = _corps_de_l_erreur(erreur)
    metadata = corps.get("metadata") if isinstance(corps.get("metadata"), dict) else {}
    if statut == 402:
        if metadata.get("limit_source") == "openrouter_in_flight_budget":
            return None
        return prochain_minuit_utc(instant)
    if statut == 429:
        entetes = _entetes_de_l_erreur(erreur, corps)
        de_la_plateforme = any(nom.startswith("x-ratelimit-") for nom in entetes) or (
            metadata.get("error_type") == "rate_limit_exceeded"
            and not metadata.get("provider_code")
            and not metadata.get("provider_name")
        )
        if not de_la_plateforme:
            return None
        return _remise_a_zero_annoncee(entetes.get("x-ratelimit-reset"), instant) or prochain_minuit_utc(instant)
    return None


def ecarter_si_refus(cle, erreur, rang=None):
    """
    Ecarte la cle si l'erreur est un refus de la cle. True si elle a ete ecartee (l'appelant passe a la
    suivante), False sinon (l'erreur n'a rien a voir avec la cle : l'appelant la traite comme avant).
    """
    retour = refus_de_la_cle(erreur)
    if retour is None:
        return False
    ecarter(cle, retour)
    quand = "jusqu'au redemarrage" if retour == JAMAIS else (
        "jusqu'a " + datetime.fromtimestamp(retour, tz=timezone.utc).strftime("%d/%m/%Y %H:%M:%S UTC")
    )
    logging.warning(f"[CLES OPENROUTER] cle n°{rang if rang else '?'} ecartee {quand} : {erreur}")
    return True
