"""Habillage des graphiques natifs des présentations : valeurs lisibles, dessin allégé.

Le graphique reste un vrai graphique PowerPoint, modifiable par la personne.
"""
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION
from pptx.oxml.ns import qn
from pptx.util import Pt

from core.couleurs_documents import contraste

# Au delà, des valeurs écrites partout se chevauchent : on garde alors l'échelle.
MAX_VALEURS_ECRITES = 12
# Une part de camembert plus petite que cela ne contient pas son pourcentage : il est écrit à côté.
PART_MINIMALE_DEDANS = 0.06
# Deux fins de courbes plus proches que cette part de l'échelle : étiquettes écartées.
ECART_FINS_PROCHES = 0.08


def _format_nombres(valeurs: list) -> str:
    """Séparateur de milliers, avec autant de décimales que les données en ont (deux au plus)."""
    decimales = 0
    for valeur in valeurs:
        fraction = f"{abs(valeur):.2f}".split(".")[1].rstrip("0")
        decimales = max(decimales, len(fraction))
    return "#,##0" + ("." + "0" * decimales if decimales else "")


def nom_a_afficher(donnees: dict) -> str:
    """Nom de la série unique (souvent l'unité), à écrire au dessus du graphique. Vide sinon.

    Le camembert a déjà sa légende, et une série sans nom n'a rien à annoncer."""
    series = donnees.get("series") or []
    if len(series) != 1 or str(donnees.get("type", "")).strip().lower() == "camembert":
        return ""
    return str(series[0].get("nom") or "").strip()


def _fixer_format(etiquette, format_nombres: str) -> None:
    """Format des nombres d'une étiquette isolée, que python-pptx n'expose pas."""
    element = etiquette._dLbl
    format_xml = element.makeelement(qn("c:numFmt"), {"formatCode": format_nombres, "sourceLinked": "0"})
    suivants = {qn(f"c:{nom}") for nom in ("spPr", "txPr", "dLblPos", "showLegendKey")}
    rang = next(i for i, enfant in enumerate(element) if enfant.tag in suivants)
    element.insert(rang, format_xml)


def _etiqueter_fins(traces, valeurs_par_serie: list, etendue: float) -> None:
    """Sur des courbes, seule la dernière valeur de chaque ligne est écrite."""
    fins = [valeurs[-1] for valeurs in valeurs_par_serie]
    for rang, serie in enumerate(traces.series):
        position = XL_LABEL_POSITION.RIGHT
        proches = [f for n, f in enumerate(fins) if n != rang and abs(f - fins[rang]) <= etendue * ECART_FINS_PROCHES]
        if proches:
            dessus = fins[rang] > max(proches) or (fins[rang] == max(proches) and rang == 0)
            position = XL_LABEL_POSITION.ABOVE if dessus else XL_LABEL_POSITION.BELOW
        etiquette = serie.points[len(valeurs_par_serie[rang]) - 1].data_label
        etiquette.has_text_frame = False
        etiquette.show_value = True
        etiquette.show_category_name = False
        etiquette.show_series_name = False
        etiquette.position = position
        etiquette.font.bold = True


def _etiqueter_parts(serie, valeurs: list, couleurs: list, couleur_texte: RGBColor) -> None:
    """Pourcentage de chaque part, en clair sur une part foncée et en foncé sur une part claire."""
    total = sum(abs(v) for v in valeurs) or 1
    blanc = RGBColor(0xFF, 0xFF, 0xFF)
    for n, point in enumerate(serie.points):
        fond = str(couleurs[n % len(couleurs)])
        dedans = abs(valeurs[n]) / total >= PART_MINIMALE_DEDANS
        etiquette = point.data_label
        etiquette.has_text_frame = False
        etiquette.show_value = False
        etiquette.show_category_name = False
        etiquette.show_series_name = False
        etiquette.position = XL_LABEL_POSITION.CENTER if dedans else XL_LABEL_POSITION.OUTSIDE_END
        if not dedans:
            etiquette.font.color.rgb = couleur_texte
        elif contraste(fond, "FFFFFF") >= contraste(fond, str(couleur_texte)):
            etiquette.font.color.rgb = blanc
        else:
            etiquette.font.color.rgb = couleur_texte
        _fixer_format(etiquette, "0%")
        # python-pptx n'expose pas le pourcentage sur une étiquette isolée : sans cela la valeur brute s'affiche.
        for nom, val in (("c:showVal", "0"), ("c:showPercent", "1")):
            etiquette._dLbl.find(qn(nom)).set("val", val)


def habiller(graphique, type_graphique, theme: dict, taille_pt: int, couleur_texte: RGBColor,
             couleur_grille: RGBColor, couleurs_series: list) -> None:
    """Applique couleurs, valeurs, échelle et ordre à un graphique qui vient d'être posé."""
    graphique.font.size = Pt(taille_pt)
    graphique.font.name = theme["police"]
    graphique.font.color.rgb = couleur_texte
    graphique.has_title = False
    traces = graphique.plots[0]
    valeurs = [[float(v or 0) for v in serie.values] for serie in traces.series]
    camembert = type_graphique == XL_CHART_TYPE.PIE
    courbes = type_graphique == XL_CHART_TYPE.LINE_MARKERS
    graphique.has_legend = len(valeurs) > 1 or camembert
    if graphique.has_legend:
        graphique.legend.position = XL_LEGEND_POSITION.BOTTOM
        graphique.legend.include_in_layout = False
        # Écrite aussi sur la légende : l'aperçu de l'application y lit la couleur du texte.
        graphique.legend.font.color.rgb = couleur_texte

    if camembert:
        traces.has_data_labels = True
        traces.data_labels.number_format = "0%"
        traces.data_labels.number_format_is_linked = False
        traces.data_labels.show_percentage = True
        traces.data_labels.show_value = False
        for n, point in enumerate(traces.series[0].points):
            point.format.fill.solid()
            point.format.fill.fore_color.rgb = couleurs_series[n % len(couleurs_series)]
        _etiqueter_parts(traces.series[0], valeurs[0], couleurs_series, couleur_texte)
        return

    for n, serie in enumerate(traces.series):
        couleur = couleurs_series[n % len(couleurs_series)]
        if courbes:
            serie.smooth = False
            serie.format.line.color.rgb = couleur
            serie.marker.format.fill.solid()
            serie.marker.format.fill.fore_color.rgb = couleur
        else:
            serie.format.fill.solid()
            serie.format.fill.fore_color.rgb = couleur
            serie.invert_if_negative = False

    toutes = [v for serie in valeurs for v in serie]
    format_nombres = _format_nombres(toutes)
    ecrire = not courbes and len(toutes) <= MAX_VALEURS_ECRITES
    abscisses, echelle = graphique.category_axis, graphique.value_axis
    abscisses.has_major_gridlines = False
    abscisses.tick_labels.font.color.rgb = echelle.tick_labels.font.color.rgb = couleur_texte
    if min(toutes) < 0:
        abscisses.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    # PowerPoint empile les barres horizontales de bas en haut : on rétablit l'ordre donné.
    if type_graphique == XL_CHART_TYPE.BAR_CLUSTERED:
        abscisses.reverse_order = True
    echelle.tick_labels.number_format = format_nombres
    echelle.tick_labels.number_format_is_linked = False
    echelle.visible = not ecrire
    echelle.has_major_gridlines = not ecrire
    # Des nombres entiers sur une petite échelle : un pas de 1, sinon les graduations se répètent (0, 1, 1, 2).
    if not ecrire and "." not in format_nombres and max(toutes) - min(0, min(toutes)) <= 10:
        echelle.major_unit = 1
    if not ecrire:
        echelle.major_gridlines.format.line.color.rgb = couleur_grille
        echelle.format.line.fill.background()

    if courbes:
        _etiqueter_fins(traces, valeurs, max(toutes) - min(toutes))
        for serie in traces.series:
            etiquette = serie.points[len(serie.values) - 1].data_label
            _fixer_format(etiquette, format_nombres)
    elif ecrire:
        traces.gap_width = 60
        traces.has_data_labels = True
        etiquettes = traces.data_labels
        etiquettes.number_format = format_nombres
        etiquettes.number_format_is_linked = False
        etiquettes.show_value = True
        etiquettes.position = XL_LABEL_POSITION.OUTSIDE_END
