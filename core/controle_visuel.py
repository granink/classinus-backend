"""Contrôle visuel des documents générés (Word, PDF, PowerPoint, Excel).

Après la fabrication d'un fichier, on regarde le rendu réel des pages et on prévient le modèle quand quelque
chose ne va pas : texte ou image qui touche ou dépasse le bord, page vide, dernière page presque vide, et pour
Excel cellule qui affiche ### (colonne trop étroite pour son nombre ou sa date). Le modèle corrige alors son
contenu et rappelle l'outil.

Le rendu vient d'un PDF : celui que WeasyPrint vient de produire pour un PDF, ou la conversion locale
(LibreOffice, voir core/pagination_word.py) pour Word, PowerPoint et Excel. On mesure ce PDF avec PyMuPDF, sans
appeler de modèle : c'est rapide, gratuit et le résultat ne change pas d'un essai à l'autre.

Un contrôle ne fait jamais échouer une génération : au moindre problème (conversion impossible, PDF illisible),
on renvoie une liste vide et le document est livré comme avant.

Réglages (variables d'environnement, lues à chaque appel) :
    DOCUMENTS_CONTROLE_VISUEL        "0" coupe le contrôle, tout autre valeur le laisse actif
    DOCUMENTS_CONTROLE_PAGES_MAX     au delà de ce nombre de pages ou de diapositives, pas de contrôle (60)
    DOCUMENTS_CONTROLE_VISION        "0" coupe le regard d'un modèle de vision sur les pages (voir plus bas)
    DOCUMENTS_CONTROLE_VISION_PAGES  nombre maximal de pages ou diapositives montrées au modèle de vision (12)

Deuxième regard, automatique : après les mesures, un modèle de vision (Gemini) regarde les pages rendues en images
et signale ce qu'une mesure ne voit pas (texte illisible sur un fond, éléments qui se chevauchent, image coupée,
formule restée en code, grand vide). Il ne remplace pas les mesures et n'échoue jamais : sans réponse du modèle
dans le délai prévu, on garde seulement les mesures.
"""
import json
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor, TimeoutError as DelaiDepasse

try:
    import pymupdf
except ImportError:  # anciennes versions de PyMuPDF
    import fitz as pymupdf

GENRES = ("word", "pdf", "powerpoint", "excel")

# Format de fichier converti en PDF pour chaque genre qui passe par la conversion locale
EXTENSIONS = {"word": "docx", "powerpoint": "pptx", "excel": "xlsx"}

PARAMETRES = {
    # Distance au bord (en points) en dessous de laquelle du texte est jugé trop près du bord. Un document
    # Word ou PDF a des marges d'au moins 1 cm : seul un contenu qui déborde arrive si près. Une diapositive
    # a des marges plus petites, on ne signale que ce qui sort vraiment.
    "marge_bord_pt": {"word": 14.0, "pdf": 14.0, "powerpoint": 4.0, "excel": 14.0},
    "tolerance_image_pt": 6.0,
    # Une dernière page qui contient au plus ce nombre de mots (hors numéros de page), soit une ou deux lignes, est jugée presque vide.
    "mots_derniere_page_max": 20,
    "pages_max_defaut": 60,
    "avertissements_max": 6,
    # Regard d'un modèle de vision.
    "vision_pages_max_defaut": 12,
    "vision_pages_par_appel": 8,
    "vision_resolution_dpi": 72,
    "vision_qualite_jpeg": 70,
    "vision_delai_secondes": 45,
    "vision_remarques_max": 6,
    "vision_taille_remarque_max": 220,
}

CONSIGNE_VISION = (
    "Tu contrôles le rendu de pages d'un document ({genre}) qui vient d'être généré. Chaque image est précédée de son "
    "numéro. Signale seulement les défauts nets, visibles et à corriger : texte coupé, illisible (contraste faible, "
    "texte sur une image sans fond lisible) ou qui sort du cadre ; éléments qui se chevauchent ; image déformée, coupée "
    "ou cassée ; formule restée en code brut au lieu d'être mise en forme ; tableau ou graphique illisible ; grand "
    "espace vide qui montre un défaut de mise en page. N'émets AUCUN avis de goût (couleurs, style, choix de police) "
    "et ne signale rien dont tu n'es pas sûr. Réponds uniquement par un tableau JSON, sans autre texte : "
    '[{{"page": numéro, "probleme": "phrase courte et précise en français"}}], ou [] s\'il n\'y a aucun défaut net.'
)
# Une cellule trop étroite pour son contenu affiche des dièses à la place du nombre ou de la date.
_RE_DIESES = re.compile(r"#{3,}")

_DRAPEAUX_SANS_ROGNAGE = pymupdf.TEXT_PRESERVE_LIGATURES | pymupdf.TEXT_PRESERVE_WHITESPACE


def actif() -> bool:
    return os.environ.get("DOCUMENTS_CONTROLE_VISUEL", "1").strip() != "0"


def pages_max() -> int:
    try:
        valeur = int(os.environ.get("DOCUMENTS_CONTROLE_PAGES_MAX", ""))
    except ValueError:
        return PARAMETRES["pages_max_defaut"]
    return valeur if valeur > 0 else PARAMETRES["pages_max_defaut"]


def vision_active() -> bool:
    return os.environ.get("DOCUMENTS_CONTROLE_VISION", "1").strip() != "0"


def vision_pages_max() -> int:
    try:
        valeur = int(os.environ.get("DOCUMENTS_CONTROLE_VISION_PAGES", ""))
    except ValueError:
        return PARAMETRES["vision_pages_max_defaut"]
    return valeur if valeur > 0 else PARAMETRES["vision_pages_max_defaut"]


def _pages_a_montrer(nombre: int, maximum: int) -> list:
    """Numéros (à partir de 1) des pages montrées au modèle de vision : toutes si elles sont peu nombreuses, sinon
    réparties régulièrement, première et dernière comprises."""
    if nombre <= maximum:
        return list(range(1, nombre + 1))
    if maximum == 1:
        return [1]
    pas = (nombre - 1) / (maximum - 1)
    return sorted({1 + round(i * pas) for i in range(maximum)})


def _lire_remarques(texte: str, pages_valides: set) -> list:
    """[(page, phrase)] extraites de la réponse du modèle de vision. Ignore tout ce qui n'est pas au bon format."""
    if not texte:
        return []
    trouve = re.search(r"\[.*\]", texte, re.DOTALL)
    if not trouve:
        return []
    try:
        liste = json.loads(trouve.group(0))
    except ValueError:
        return []
    remarques = []
    for element in liste if isinstance(liste, list) else []:
        if not isinstance(element, dict):
            continue
        try:
            page = int(element.get("page"))
        except (TypeError, ValueError):
            continue
        phrase = str(element.get("probleme") or "").strip()
        if page in pages_valides and phrase:
            remarques.append((page, phrase[: PARAMETRES["vision_taille_remarque_max"]]))
    return remarques[: PARAMETRES["vision_remarques_max"]]


def _regarder_lot(images: list, genre: str):
    from core.description_multimedia import examiner_images

    return examiner_images(images, CONSIGNE_VISION.format(genre="présentation" if genre == "powerpoint" else "document"))


def regard_modele_vision(document, genre: str) -> list:
    """Phrases pour le modèle de génération : ce que le regard du modèle de vision a trouvé sur les pages rendues.
    `document` : PDF ouvert avec PyMuPDF. Liste vide si rien n'est signalé ou si le regard est impossible."""
    if not vision_active() or genre not in GENRES:
        return []
    try:
        numeros = _pages_a_montrer(len(document), vision_pages_max())
        images = []
        for numero in numeros:
            pixels = document[numero - 1].get_pixmap(dpi=PARAMETRES["vision_resolution_dpi"])
            mot = "Diapositive" if genre == "powerpoint" else "Page"
            images.append((pixels.tobytes("jpeg", jpg_quality=PARAMETRES["vision_qualite_jpeg"]), "image/jpeg",
                           f"{mot} {numero}"))
        taille = PARAMETRES["vision_pages_par_appel"]
        lots = [images[i:i + taille] for i in range(0, len(images), taille)]
        remarques = []
        with ThreadPoolExecutor(max_workers=len(lots)) as executeur:
            futurs = [executeur.submit(_regarder_lot, lot, genre) for lot in lots]
            for futur in futurs:
                try:
                    remarques += _lire_remarques(futur.result(timeout=PARAMETRES["vision_delai_secondes"]), set(numeros))
                except DelaiDepasse:
                    logging.warning("Contrôle visuel : le modèle de vision a mis trop de temps.")
        mot = "Diapositive" if genre == "powerpoint" else "Page"
        return [f"{mot} {page} : {phrase}" for page, phrase in sorted(remarques)][: PARAMETRES["vision_remarques_max"]]
    except Exception as e:
        logging.warning("Contrôle visuel : regard du modèle de vision impossible : %s", e)
        return []


def _mots_hors_numeros(mots: list) -> int:
    """Nombre de mots d'une page sans compter les numéros de page (suites de chiffres)."""
    return sum(1 for m in mots if not m[4].strip().isdigit())


def _liste_pages(numeros: list) -> str:
    return ", ".join(str(n) for n in numeros)


def _phrase_bord(numeros: list, genre: str) -> str:
    if genre == "excel":
        pluriel = len(numeros) > 1
        return (
            f"{'Pages imprimées' if pluriel else 'Page imprimée'} {_liste_pages(numeros)} : du contenu touche le bord "
            "de la page. Cause probable : un graphique trop grand ou une colonne très large (réduis `largeurs` ou le "
            "nombre de colonnes)."
        )
    if genre == "powerpoint":
        pluriel = len(numeros) > 1
        return (
            f"{'Diapositives' if pluriel else 'Diapositive'} {_liste_pages(numeros)} : du texte dépasse du bord "
            "de la diapositive. Raccourcis ce texte ou répartis-le sur deux diapositives."
        )
    pluriel = len(numeros) > 1
    return (
        f"{'Pages' if pluriel else 'Page'} {_liste_pages(numeros)} : du texte ou une image touche le bord de la "
        "page. Cause probable : un tableau trop large (réduis le nombre de colonnes ou raccourcis les cellules) "
        "ou une ligne qui ne se coupe pas (longue adresse, mot très long, image trop grande)."
    )


def _phrase_dieses(numeros: list) -> str:
    pluriel = len(numeros) > 1
    return (
        f"{'Pages imprimées' if pluriel else 'Page imprimée'} {_liste_pages(numeros)} : des cellules affichent ### "
        "au lieu de leur valeur, car la colonne est trop étroite pour le nombre ou la date. Élargis ces colonnes "
        "(`largeurs`) ou choisis un format plus court."
    )


def _phrase_vide(numeros: list, genre: str) -> str:
    pluriel = len(numeros) > 1
    if genre == "powerpoint":
        return (
            f"{'Diapositives' if pluriel else 'Diapositive'} {_liste_pages(numeros)} : "
            f"{'vides' if pluriel else 'vide'}. Ajoute leur contenu ou retire-les."
        )
    return (
        f"{'Pages' if pluriel else 'Page'} {_liste_pages(numeros)} : "
        f"{'vides' if pluriel else 'vide'} (saut de page en trop, ou contenu qui ne rentre pas). "
        "Retire le saut de page inutile."
    )


def _phrase_derniere_page(mots: int, pages: int) -> str:
    return (
        f"La dernière page ne contient presque rien ({mots} mot(s)). Raccourcis un peu le document (texte, marges, "
        f"interligne) pour qu'il tienne sur {pages - 1} page(s), ou ajoute du contenu pour la remplir."
    )


def analyser_pdf(pdf: bytes, genre: str) -> dict:
    """Mesure le rendu d'un PDF. Renvoie {"pages": nombre de pages ou None, "avertissements": [phrases pour le modèle]}.

    `genre` : "word", "pdf", "powerpoint" (une page de PDF est une diapositive) ou "excel" (une page imprimée).
    Ne lève jamais d'exception.
    """
    resultat = {"pages": None, "avertissements": []}
    if genre not in GENRES or not pdf:
        return resultat
    try:
        document = pymupdf.open(stream=pdf, filetype="pdf")
    except Exception as e:
        logging.warning("Contrôle visuel : PDF illisible : %s", e)
        return resultat
    try:
        nombre = len(document)
        resultat["pages"] = nombre
        if nombre == 0 or nombre > pages_max():
            return resultat
        marge = PARAMETRES["marge_bord_pt"][genre]
        tolerance_image = PARAMETRES["tolerance_image_pt"]
        pages_au_bord, pages_vides, pages_dieses, mots_derniere_page = [], [], [], 0
        for numero, page in enumerate(document, 1):
            cadre = page.rect
            mots = page.get_text("words", flags=_DRAPEAUX_SANS_ROGNAGE)
            au_bord = any(
                m[0] < marge or m[1] < marge or m[2] > cadre.width - marge or m[3] > cadre.height - marge
                for m in mots
            )
            images = []
            if genre != "powerpoint":
                # Pour une présentation, une image en plein cadre est rognée et peut sortir du cadre sans défaut.
                images = page.get_image_info()
                au_bord = au_bord or any(
                    i["bbox"][0] < -tolerance_image or i["bbox"][1] < -tolerance_image
                    or i["bbox"][2] > cadre.width + tolerance_image or i["bbox"][3] > cadre.height + tolerance_image
                    for i in images
                )
            if au_bord:
                pages_au_bord.append(numero)
            if genre == "excel" and any(_RE_DIESES.fullmatch(m[4].strip()) for m in mots):
                pages_dieses.append(numero)
            # Un numéro de page seul (pied de page) ne remplit pas une page : elle reste vide.
            if not _mots_hors_numeros(mots) and not images and not page.get_drawings():
                pages_vides.append(numero)
            if numero == nombre:
                mots_derniere_page = _mots_hors_numeros(mots)
        phrases = []
        if pages_dieses:
            phrases.append(_phrase_dieses(pages_dieses))
        if pages_au_bord:
            phrases.append(_phrase_bord(pages_au_bord, genre))
        if pages_vides:
            phrases.append(_phrase_vide(pages_vides, genre))
        derniere_vide = nombre in pages_vides
        if (
            genre in ("word", "pdf") and nombre >= 2 and not derniere_vide
            and mots_derniere_page <= PARAMETRES["mots_derniere_page_max"]
        ):
            phrases.append(_phrase_derniere_page(mots_derniere_page, nombre))
        limite = PARAMETRES["avertissements_max"]
        resultat["avertissements"] = [
            "Le contrôle visuel du rendu signale : " + phrase for phrase in phrases[:limite]
        ]
        resultat["avertissements"] += [
            "En regardant le rendu, on voit : " + phrase for phrase in regard_modele_vision(document, genre)
        ]
        return resultat
    except Exception as e:
        logging.warning("Contrôle visuel impossible : %s", e)
        return {"pages": resultat["pages"], "avertissements": []}
    finally:
        document.close()


def analyser_fichier(contenu: bytes, genre: str):
    """Mesure le rendu d'un fichier Word, PowerPoint ou Excel après une conversion locale en PDF. Renvoie le même dict que
    analyser_pdf, ou None si la conversion n'est pas possible. Ne tient pas compte du réglage `actif` : c'est à
    l'appelant de décider s'il veut les avertissements (le nombre de pages sert aussi à d'autres choses)."""
    if genre not in EXTENSIONS:
        return None
    from core.pagination_word import pdf_du_fichier

    pdf = pdf_du_fichier(contenu, EXTENSIONS[genre])
    if pdf is None:
        return None
    return analyser_pdf(pdf, genre)
