"""
Publier une page du workspace avec un lien (04/12/2026, demande de Bourama : Classinus doit pouvoir faire exactement
comme Claude).

Avant, le seul moyen d'avoir un lien en ligne passait par deployer_site, qui dépend d'UNE clé Vercel de la plateforme
(VERCEL_API_TOKEN) : sans elle, l'outil n'était même pas proposé. Ici, la page est servie par Classinus lui-même, par
le partage par lien déjà en place (core/partages_visuels.py, page /partage/<id> du frontend, iframe isolée sans accès
au compte de personne). Aucune clé de plateforme, aucun compte tiers.

Le site est un fichier HTML du workspace. Ses feuilles de style, scripts et images locaux sont fondus dans la page
(un seul document), car le lien sert un seul document. Les ressources distantes (https://...) restent des liens.
Republier avec le même partage_id met à jour la même adresse. Les liens sont réservés à leur propriétaire pour la mise
à jour et arrêtables à tout moment.
"""
import base64
import mimetypes
import os
import posixpath
import re

TAILLE_IMAGE_MAX_PAR_DEFAUT = 400_000
URL_SITE_PAR_DEFAUT = "https://classinus.com"

_LIEN_CSS = re.compile(r"<link\b[^>]*>", re.IGNORECASE)
_SCRIPT = re.compile(r"<script\b([^>]*)\bsrc\s*=\s*(\"[^\"]*\"|'[^']*')([^>]*)>\s*</script>", re.IGNORECASE)
_IMG = re.compile(r"(<img\b[^>]*?\bsrc\s*=\s*)(\"[^\"]*\"|'[^']*')", re.IGNORECASE)
_ATTR_HREF = re.compile(r"\bhref\s*=\s*(\"[^\"]*\"|'[^']*')", re.IGNORECASE)
_ATTR_REL = re.compile(r"\brel\s*=\s*(\"[^\"]*\"|'[^']*')", re.IGNORECASE)


class ErreurPublication(Exception):
    """Message destiné au modèle, déjà rédigé."""


def est_local(adresse: str) -> bool:
    a = (adresse or "").strip()
    return bool(a) and not re.match(r"^([a-z][a-z0-9+.-]*:|//|#|/)", a, re.IGNORECASE)


def adresse_publique(partage_id: str) -> str:
    base = (os.environ.get("URL_SITE_PUBLIC") or URL_SITE_PAR_DEFAUT).rstrip("/")
    return f"{base}/partage/{partage_id}"


def _resoudre(dossier_page: str, adresse: str) -> str:
    adresse = adresse.split("#", 1)[0].split("?", 1)[0]
    chemin = posixpath.normpath(posixpath.join(dossier_page, adresse))
    if chemin.startswith("..") or chemin.startswith("/") or chemin == ".":
        raise ErreurPublication(f"La ressource {adresse} sort du workspace, elle ne peut pas être incluse.")
    return chemin


def assembler(html: str, chemin_page: str, lire_texte, lire_octets, taille_image_max: int = TAILLE_IMAGE_MAX_PAR_DEFAUT):
    """Fond les ressources locales dans le HTML. lire_texte(chemin) et lire_octets(chemin) lisent le workspace et
    renvoient None si le fichier n'existe pas. Renvoie (html, fichiers_inclus, manquants)."""
    dossier = posixpath.dirname(chemin_page)
    inclus, manquants = [], []

    def css(m):
        balise = m.group(0)
        rel, href = _ATTR_REL.search(balise), _ATTR_HREF.search(balise)
        if not rel or "stylesheet" not in rel.group(1).lower() or not href:
            return balise
        adresse = href.group(1)[1:-1]
        if not est_local(adresse):
            return balise
        chemin = _resoudre(dossier, adresse)
        texte = lire_texte(chemin)
        if texte is None:
            manquants.append(chemin)
            return balise
        inclus.append(chemin)
        return "<style>\n" + texte.replace("</style", "<\\/style") + "\n</style>"

    def script(m):
        adresse = m.group(2)[1:-1]
        if not est_local(adresse):
            return m.group(0)
        chemin = _resoudre(dossier, adresse)
        texte = lire_texte(chemin)
        if texte is None:
            manquants.append(chemin)
            return m.group(0)
        inclus.append(chemin)
        autres = (m.group(1) + " " + m.group(3)).strip()
        autres = re.sub(r"\bsrc\s*=\s*(\"[^\"]*\"|'[^']*')", "", autres).strip()
        ouverture = "<script" + (" " + autres if autres else "") + ">"
        return ouverture + "\n" + texte.replace("</script", "<\\/script") + "\n</script>"

    def image(m):
        adresse = m.group(2)[1:-1]
        if not est_local(adresse):
            return m.group(0)
        chemin = _resoudre(dossier, adresse)
        octets = lire_octets(chemin)
        if octets is None:
            manquants.append(chemin)
            return m.group(0)
        if len(octets) > taille_image_max:
            manquants.append(f"{chemin} (image trop grosse : {len(octets)} octets, limite {taille_image_max})")
            return m.group(0)
        type_mime = mimetypes.guess_type(chemin)[0] or "application/octet-stream"
        inclus.append(chemin)
        return f'{m.group(1)}"data:{type_mime};base64,{base64.b64encode(octets).decode("ascii")}"'

    html = _LIEN_CSS.sub(css, html)
    html = _SCRIPT.sub(script, html)
    html = _IMG.sub(image, html)
    return html, inclus, manquants


def publier(client, user_id: str, chemin_page: str, lire_texte, lire_octets, titre: str = "", partage_id: str = "",
            taille_image_max: int = TAILLE_IMAGE_MAX_PAR_DEFAUT) -> str:
    """Crée ou met à jour le lien de la page. Renvoie le texte pour le modèle. Lève ErreurPublication ou
    ErreurPartageVisuel (traduite par l'appelant)."""
    from core.partages_visuels import creer_partage, mettre_a_jour_partage

    if not chemin_page.lower().endswith((".html", ".htm")):
        raise ErreurPublication("Le fichier à publier doit être une page .html du workspace.")
    html = lire_texte(chemin_page)
    if html is None:
        raise ErreurPublication(f"Fichier introuvable : {chemin_page}")
    code, inclus, manquants = assembler(html, chemin_page, lire_texte, lire_octets, taille_image_max)
    if partage_id.strip():
        resultat = mettre_a_jour_partage(client, user_id, partage_id.strip(), code, titre)
        identifiant, verbe = resultat["id"], "mis à jour (même adresse)"
    else:
        resultat = creer_partage(client, user_id, "widget", code, titre)
        identifiant = resultat["id"]
        verbe = "déjà publié, même adresse" if resultat.get("deja_partage") else "publié"
    lignes = [
        f"Page {verbe} : {adresse_publique(identifiant)}",
        f"partage_id : {identifiant} (à redonner pour republier au même endroit après une modification).",
        f"Ressources locales fondues dans la page : {len(inclus)}.",
        "Le lien est public pour qui le possède et peut être arrêté depuis les partages. "
        "Une seule page est servie : les autres pages .html du site ne sont pas accessibles par ce lien.",
    ]
    if manquants:
        lignes.append("Ressources locales introuvables ou trop grosses, laissées telles quelles : " + " ; ".join(manquants) + ".")
    return "\n".join(lignes)
