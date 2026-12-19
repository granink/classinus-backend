"""Aperçu d'un fichier partagé par lien : titre, description et image (19/12/2026, demande de Bourama).

L'image (1200 x 630, format des aperçus de messageries et réseaux) montre le type du fichier et son nom. Elle est
dessinée à la demande, rien n'est stocké : elle suit toujours le nom du partage.
"""
import io
import logging
import os
import threading

LIBELLES = {
    "pdf": "PDF", "doc": "Word", "docx": "Word", "xls": "Excel", "xlsx": "Excel", "csv": "CSV",
    "ppt": "PowerPoint", "pptx": "PowerPoint", "txt": "Texte", "md": "Markdown", "json": "JSON", "xml": "XML",
    "zip": "ZIP", "epub": "EPUB", "mobi": "MOBI", "png": "Image", "jpg": "Image", "jpeg": "Image", "webp": "Image",
    "mp3": "Audio", "wav": "Audio", "mp4": "Vidéo", "webm": "Vidéo", "py": "Python", "js": "JavaScript",
    "ts": "TypeScript", "html": "HTML", "css": "CSS", "tex": "LaTeX",
}
COULEURS = {
    "PDF": (220, 60, 50), "Word": (45, 100, 210), "Excel": (30, 140, 80), "PowerPoint": (215, 90, 40),
    "Image": (140, 80, 200), "Audio": (200, 70, 130), "Vidéo": (200, 70, 130),
}
COULEUR_PAR_DEFAUT = (90, 100, 120)
_POLICES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
)


def libelle_type(extension: str | None) -> str:
    ext = str(extension or "").lower()
    return LIBELLES.get(ext) or (ext.upper() if ext else "Fichier")


def apercu_fichier(fichier: dict, titre: str | None) -> dict:
    """Titre et description de l'aperçu. L'image est ajoutée par le frontend (adresse /image du partage)."""
    nom = (titre or fichier.get("nom") or "")[:120] or None
    return {"titre": nom, "description": f"{libelle_type(fichier.get('extension'))} · Classinus", "image": None}


def _police(taille: int):
    from PIL import ImageFont
    for chemin in _POLICES:
        if os.path.exists(chemin):
            try:
                return ImageFont.truetype(chemin, taille)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=taille)
    except TypeError:
        return ImageFont.load_default()


def _lignes(dessin, texte: str, police, largeur_max: int, maximum: int) -> list[str]:
    mots = texte.split()
    lignes, courante = [], ""
    for mot in mots:
        essai = f"{courante} {mot}".strip()
        if dessin.textlength(essai, font=police) <= largeur_max:
            courante = essai
            continue
        if courante:
            lignes.append(courante)
        courante = mot
        while dessin.textlength(courante, font=police) > largeur_max and len(courante) > 1:
            courante = courante[:-1]
    if courante:
        lignes.append(courante)
    if len(lignes) > maximum:
        lignes = lignes[:maximum]
        lignes[-1] = lignes[-1].rstrip(". ")[:-1] + "…" if len(lignes[-1]) > 1 else "…"
    return lignes


TAILLE_MAX_PREMIERE_PAGE = 20 * 1024 * 1024
EXTENSIONS_IMAGE = ("png", "jpg", "jpeg", "webp")
EXTENSIONS_OFFICE = ("doc", "docx", "xls", "xlsx", "ppt", "pptx", "odt", "ods", "odp", "rtf")
BUCKET_APERCUS = "partages_apercus"


def _contenu_du_fichier(url: str) -> bytes | None:
    """Octets du fichier partagé, lus dans le stockage de Classinus (jamais par une adresse extérieure)."""
    from core import stockage_r2
    reste = str(url or "").split("/fichiers/r2/", 1)[-1]
    bucket, _, chemin = reste.partition("/")
    if not bucket or not chemin:
        return None
    try:
        meta = stockage_r2._client.head_object(Bucket=stockage_r2.R2_BUCKET_NAME, Key=stockage_r2._cle_objet(bucket, chemin))
        if int(meta.get("ContentLength") or 0) > TAILLE_MAX_PREMIERE_PAGE:
            return None
        return stockage_r2.from_(bucket).download(chemin)
    except Exception as e:
        logging.warning("APERCU FICHIER : lecture impossible (%s) : %s", bucket, e)
        return None


def premiere_page(fichier: dict):
    """Image de la première page du fichier (PDF, Word, Excel, PowerPoint, image), ou None si ce n'est pas possible.
    Jamais d'exception : sans première page, l'aperçu garde seulement le badge et le nom."""
    from PIL import Image
    extension = str(fichier.get("extension") or "").lower()
    if extension not in EXTENSIONS_IMAGE + EXTENSIONS_OFFICE + ("pdf",):
        return None
    contenu = _contenu_du_fichier(fichier.get("url"))
    if not contenu:
        return None
    try:
        if extension in EXTENSIONS_IMAGE:
            return Image.open(io.BytesIO(contenu)).convert("RGB")
        if extension in EXTENSIONS_OFFICE:
            from core.conversion_office import convertir_vers_pdf
            contenu = convertir_vers_pdf(contenu, "." + extension)
        import fitz
        with fitz.open(stream=contenu, filetype="pdf") as document:
            if document.page_count < 1:
                return None
            pixmap = document[0].get_pixmap(matrix=fitz.Matrix(1.6, 1.6), alpha=False)
            return Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    except Exception as e:
        logging.warning("APERCU FICHIER : première page impossible (%s) : %s", extension, e)
        return None


def image_fichier(fichier: dict, titre: str | None, page=None) -> bytes:
    """Image d'aperçu 1200 x 630 : la première page à gauche (quand on l'a), le badge du type, le nom et Classinus."""
    from PIL import Image, ImageDraw
    libelle = libelle_type(fichier.get("extension"))
    couleur = COULEURS.get(libelle, COULEUR_PAR_DEFAUT)
    nom = (titre or fichier.get("nom") or "Fichier")[:120]

    image = Image.new("RGB", (1200, 630), (18, 18, 22))
    d = ImageDraw.Draw(image)
    d.rounded_rectangle((60, 60, 1140, 570), radius=36, fill=(30, 30, 38), outline=(60, 60, 72), width=2)

    gauche = 110
    if page is not None:
        # La page tient dans un cadre de 380 x 450, coupée par le bas si elle est plus haute que large.
        cadre_l, cadre_h = 380, 450
        echelle = cadre_l / page.width
        hauteur = max(1, int(page.height * echelle))
        vignette = page.resize((cadre_l, hauteur), Image.LANCZOS).crop((0, 0, cadre_l, min(hauteur, cadre_h)))
        cadre_h = vignette.height
        y0 = 60 + (510 - cadre_h) // 2
        d.rounded_rectangle((gauche - 4, y0 - 4, gauche + cadre_l + 4, y0 + cadre_h + 4), radius=10, fill=(70, 70, 84))
        image.paste(vignette, (gauche, y0))
        gauche = gauche + cadre_l + 60

    largeur_texte = 1140 - 50 - gauche
    d.rounded_rectangle((gauche, 110, gauche + 300, 110 + 110), radius=24, fill=couleur)
    police_type = _police(56)
    largeur = d.textlength(libelle.upper(), font=police_type)
    d.text((gauche + (300 - largeur) / 2, 110 + 55), libelle.upper(), font=police_type, fill=(255, 255, 255), anchor="lm")
    police_nom = _police(54 if page is None else 46)
    y = 262
    for ligne in _lignes(d, nom, police_nom, largeur_texte, 3):
        d.text((gauche, y), ligne, font=police_nom, fill=(245, 245, 248))
        y += 72 if page is None else 62
    d.text((gauche, 536), "Classinus", font=_police(32), fill=(150, 150, 165), anchor="ls")
    sortie = io.BytesIO()
    image.save(sortie, format="PNG", optimize=True)
    return sortie.getvalue()


def _chemin_apercu(partage_id: str) -> str:
    return f"{partage_id}.png"


def image_du_partage(partage_id: str, fichier: dict, titre: str | None) -> bytes:
    """Image d'aperçu d'un partage : lue dans le stockage si elle y est déjà, sinon dessinée puis gardée."""
    from core import stockage_r2
    try:
        return stockage_r2.from_(BUCKET_APERCUS).download(_chemin_apercu(partage_id))
    except Exception:
        pass
    contenu = image_fichier(fichier, titre, premiere_page(fichier))
    try:
        stockage_r2.from_(BUCKET_APERCUS).upload(_chemin_apercu(partage_id), contenu, {"content-type": "image/png"})
    except Exception as e:
        logging.warning("APERCU FICHIER : image non gardée (%s) : %s", partage_id, e)
    return contenu


def preparer_en_fond(partage_id: str, fichier: dict, titre: str | None) -> None:
    """Dessine l'image tout de suite après le partage, sans faire attendre la personne : la première page d'un
    document Word peut prendre plusieurs secondes, et les messageries n'attendent pas."""
    def travail():
        try:
            image_du_partage(partage_id, fichier, titre)
        except Exception as e:
            logging.warning("APERCU FICHIER : préparation impossible (%s) : %s", partage_id, e)
    threading.Thread(target=travail, daemon=True).start()
