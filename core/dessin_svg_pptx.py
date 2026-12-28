"""Dessins SVG écrits par le modèle, placés dans les diapositives en image vectorielle avec une copie PNG.

PowerPoint récent affiche le SVG (net à toute taille, convertible en formes) ; les autres lecteurs affichent le PNG.
Le SVG est nettoyé (aucun script, aucune ressource extérieure) puis rendu par Chromium, sans réseau.
"""
import hashlib
import io
import logging
import threading
from collections import OrderedDict

from lxml import etree
from pptx.opc.package import Part
from pptx.oxml.ns import qn

CLE = "svg"
_PARAMETRES = {"octets_max": 200_000, "largeur_px": 2000, "cache_max": 32, "delai_ms": 15_000}
_NS_SVG = "http://www.w3.org/2000/svg"
_NS_BLIP = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
_EXTENSION = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
_RELATION = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
_INTERDITS = {"script", "foreignObject", "a", "iframe", "animate", "animateTransform", "animateMotion", "set"}
_cache: "OrderedDict[str, dict]" = OrderedDict()
_verrou = threading.Lock()

# Textes qui sortent du dessin ou qui se chevauchent, mesurés dans la page.
_MESURER = """() => {
  const cadre = document.querySelector('svg').getBoundingClientRect();
  const t = [...document.querySelectorAll('svg text')].map(e => [e.getBoundingClientRect(), e.textContent.trim()])
    .filter(([r, s]) => s && r.width);
  const court = s => s.slice(0, 40);
  const sortis = t.filter(([r]) => r.left < cadre.left - 2 || r.right > cadre.right + 2
    || r.top < cadre.top - 2 || r.bottom > cadre.bottom + 2).map(([, s]) => court(s));
  const croises = [];
  t.forEach(([a, x], i) => t.slice(i + 1).forEach(([b, y]) => {
    const l = Math.min(a.right, b.right) - Math.max(a.left, b.left);
    const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (l > 4 && h > Math.min(a.height, b.height) * 0.3) croises.push(court(x) + ' / ' + court(y));
  }));
  return {sortis: sortis.slice(0, 5), croises: croises.slice(0, 5)};
}"""


def nettoyer(source: str) -> tuple:
    """Renvoie (svg sûr, largeur, hauteur). ValueError si le dessin est illisible ou trop lourd."""
    octets = str(source).strip().encode("utf-8")
    if len(octets) > _PARAMETRES["octets_max"]:
        raise ValueError("il dépasse 200 Ko")
    if b"<!DOCTYPE" in octets or b"<!ENTITY" in octets:
        raise ValueError("DOCTYPE et ENTITY sont refusés")
    try:
        racine = etree.fromstring(octets, etree.XMLParser(resolve_entities=False, no_network=True,
                                                          remove_comments=True, remove_pis=True))
    except etree.XMLSyntaxError as e:
        raise ValueError(f"XML invalide ({str(e)[:120]})") from e
    if racine.tag != f"{{{_NS_SVG}}}svg":
        raise ValueError(f'la racine doit être <svg xmlns="{_NS_SVG}">')
    for element in list(racine.iter()):
        nom = etree.QName(element).localname
        if nom in _INTERDITS:
            element.getparent().remove(element)
            continue
        for attribut, valeur in list(element.attrib.items()):
            court = etree.QName(attribut).localname.lower()
            distant = court == "href" and not valeur.startswith(("#", "data:image/png", "data:image/jpeg"))
            if court.startswith("on") or distant or _url_distante(valeur):
                del element.attrib[attribut]
        if nom == "style" and element.text and ("@import" in element.text or _url_distante(element.text)):
            element.text = ""
    try:
        boite = [float(v) for v in racine.get("viewBox", "").replace(",", " ").split()]
        largeur, hauteur = (boite[2], boite[3]) if len(boite) == 4 else (
            float(racine.get("width", "").removesuffix("px")), float(racine.get("height", "").removesuffix("px")))
    except ValueError as e:
        raise ValueError("il faut un viewBox") from e
    if not (largeur > 0 and hauteur > 0 and 0.2 <= largeur / hauteur <= 5):
        raise ValueError("viewBox vide ou trop allongé")
    if not racine.get("viewBox"):
        racine.set("viewBox", f"0 0 {largeur:g} {hauteur:g}")
    px = _PARAMETRES["largeur_px"]
    taille = (px, round(px * hauteur / largeur))
    if taille[1] > px:
        taille = (round(px * largeur / hauteur), px)
    racine.set("width", str(taille[0]))
    racine.set("height", str(taille[1]))
    return etree.tostring(racine, encoding="unicode"), *taille


def _url_distante(valeur: str) -> bool:
    """Vrai si un url(...) pointe ailleurs que dans le dessin lui-même."""
    morceaux = valeur.lower().split("url(")[1:]
    return any(not m.lstrip(" \"'").startswith("#") for m in morceaux)


def cle(source: str) -> str:
    return "svg:" + hashlib.sha256(str(source).encode("utf-8")).hexdigest()


def rendre(sources: dict) -> dict:
    """{clé: source} donne {clé: rendu ou {"erreur": ...}}. Un seul navigateur, les rendus connus sont gardés."""
    resultats, a_faire = {}, {}
    for nom, source in sources.items():
        with _verrou:
            connu = _cache.get(nom)
        if connu:
            resultats[nom] = connu
            continue
        try:
            a_faire[nom] = nettoyer(source)
        except ValueError as e:
            logging.warning(f"Dessin SVG refusé : {e}")
            resultats[nom] = {"erreur": str(e)}
    if not a_faire:
        return resultats
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            navigateur = pw.chromium.launch()
            try:
                page = navigateur.new_page(java_script_enabled=False)
                page.set_default_timeout(_PARAMETRES["delai_ms"])
                page.route("**/*", lambda route: route.abort())
                for nom, (svg, largeur, hauteur) in a_faire.items():
                    page.set_viewport_size({"width": largeur, "height": hauteur})
                    page.set_content(f'<body style="margin:0;font-size:0">{svg}</body>')
                    mesures = page.evaluate(_MESURER)
                    png = page.screenshot(omit_background=True)
                    rendu = {"png": png, "svg": svg.encode("utf-8"), "largeur": largeur,
                             "hauteur": hauteur, **mesures}
                    resultats[nom] = rendu
                    with _verrou:
                        _cache[nom] = rendu
                        while len(_cache) > _PARAMETRES["cache_max"]:
                            _cache.popitem(last=False)
            finally:
                navigateur.close()
    except Exception as e:
        logging.warning(f"Rendu des dessins SVG impossible : {e}")
        for nom in a_faire:
            resultats.setdefault(nom, {"erreur": "le rendu a échoué sur le serveur"})
    return resultats


def ranger(rendus: dict, visuels_par_diapositive: list, fichiers: dict, avertissements: list) -> None:
    """Ajoute les PNG aux images prêtes et signale au modèle ce qu'il doit redessiner."""
    for rang, visuels in enumerate(visuels_par_diapositive, start=1):
        for visuel in visuels:
            rendu = rendus.get(visuel.get("url")) if visuel.get("genre") == "image" else None
            if not rendu:
                continue
            if "erreur" in rendu:
                visuel["ignores"].append(f"le dessin SVG n'a pas été ajouté : {rendu['erreur']}. Corrige-le.")
                avertissements.append(f"Diapositive demandée {rang} : {visuel['ignores'].pop()}")
                visuels.remove(visuel)
                continue
            fichiers[visuel["url"]] = (rendu["png"], rendu["largeur"], rendu["hauteur"])
            for mesure, phrase in (("sortis", "des textes sortent du dessin SVG"),
                                   ("croises", "des textes du dessin SVG se chevauchent")):
                if rendu.get(mesure):
                    avertissements.append(
                        f"Diapositive demandée {rang} : {phrase} ({' ; '.join(rendu[mesure])}). Redessine-le.")


def joindre(presentation, rendus: dict) -> None:
    """Attache le SVG d'origine à chaque image PNG tirée d'un dessin."""
    par_png = {r["png"]: r["svg"] for r in rendus.values() if "png" in r}
    if not par_png:
        return
    paquet, poses = presentation.part.package, {}
    for diapositive in presentation.slides:
        for forme in diapositive.shapes:
            blip = forme._element.find(".//" + qn("a:blip"))
            if forme._element.tag != qn("p:pic") or blip is None or blip.get(qn("r:embed")) is None:
                continue
            svg = par_png.get(diapositive.part.related_part(blip.get(qn("r:embed"))).blob)
            if svg is None:
                continue
            if svg not in poses:
                poses[svg] = _partie_svg(paquet, svg)
            _lier(diapositive, blip, poses[svg])


def _partie_svg(paquet, svg: bytes) -> Part:
    return Part(paquet.next_partname("/ppt/media/dessin%d.svg"), "image/svg+xml", paquet, svg)


def _lier(diapositive, blip, partie: Part) -> None:
    liste = blip.find(qn("a:extLst"))
    if liste is None:
        liste = etree.SubElement(blip, qn("a:extLst"))
    extension = etree.SubElement(liste, qn("a:ext"), uri=_EXTENSION)
    svg_blip = etree.SubElement(extension, f"{{{_NS_BLIP}}}svgBlip", nsmap={"asvg": _NS_BLIP})
    svg_blip.set(qn("r:embed"), diapositive.part.relate_to(partie, _RELATION))


def attacher(presentation, diapositive, image, svg: bytes) -> None:
    """Attache le SVG d'origine à l'image PNG posée sur la diapositive (PowerPoint récent affiche le SVG)."""
    _lier(diapositive, image._element.find(".//" + qn("a:blip")), _partie_svg(presentation.part.package, svg))


def svg_attache(diapositive, image) -> bytes | None:
    """Le SVG attaché à une image déjà posée, pour le reprendre sur la suite d'une présentation."""
    blip = image._element.find(".//" + qn("a:blip"))
    for element in blip.iter(f"{{{_NS_BLIP}}}svgBlip"):
        return diapositive.part.related_part(element.get(qn("r:embed"))).blob
    return None
