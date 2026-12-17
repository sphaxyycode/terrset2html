"""Figure de matrice en SVG, dans le style d'une carte de chaleur matplotlib.

Chaque cellule porte l'effectif et sa part de la ligne (ou de la colonne) ;
la couleur suit une échelle séquentielle de 0 à 100 %, avec une barre de
couleur graduée à droite. Le SVG est autonome (styles en attributs) : le
navigateur peut le convertir tel quel en PNG.
"""

from __future__ import annotations

from dataclasses import dataclass

from markupsafe import Markup, escape

from .nombres import fmt

# Échelles séquentielles de ColorBrewer, les mêmes que Reds, Greens, Blues et
# Purples de matplotlib (9 couleurs, interpolation linéaire).
PALETTES = {
    "rouge": ["#fff5f0", "#fee0d2", "#fcbba1", "#fc9272", "#fb6a4a", "#ef3b2c", "#cb181d", "#a50f15", "#67000d"],
    "vert": ["#f7fcf5", "#e5f5e0", "#c7e9c0", "#a1d99b", "#74c476", "#41ab5d", "#238b45", "#006d2c", "#00441b"],
    "bleu": ["#f7fbff", "#deebf7", "#c6dbef", "#9ecae1", "#6baed6", "#4292c6", "#2171b5", "#08519c", "#08306b"],
    "violet": ["#fcfbfd", "#efedf5", "#dadaeb", "#bcbddc", "#9e9ac8", "#807dba", "#6a51a3", "#54278f", "#3f007d"],
}
SEUIL_TEXTE_CLAIR = 0.4  # au-delà de 40 %, le texte de la cellule passe en blanc



@dataclass(frozen=True)
class Theme:
    """Habillage d'une figure : police, encres, cadre et séparation des cellules."""

    police: str
    echelle: float = 1.0          # taille des textes par rapport à DejaVu Sans
    chasse: float = 1.0           # largeur des lettres, idem
    encre: str = "#000000"
    encre_2: str = "#000000"      # titres des axes, graduations, deuxième ligne du titre
    ecart: float = 0              # filet blanc entre les cellules
    cadre: bool = True            # cadre noir et tirets de graduation, comme matplotlib
    pastilles: bool = False       # couleur de chaque classe à côté de son nom


MATPLOTLIB = Theme("'DejaVu Sans', Verdana, 'Bitstream Vera Sans', Arial, sans-serif")
LATEX = Theme("'T2H LM Roman', 'Latin Modern Roman', 'LM Roman 10', 'CMU Serif', Georgia, serif", echelle=1.15)
TALLINN = Theme("'T2H Sans', Calibri, Carlito, 'Segoe UI', Arial, sans-serif", echelle=1.24, chasse=0.78,
                encre="#1F3A4D", encre_2="#4A5F6B", ecart=2, cadre=False, pastilles=True)


def couleur(palette: str, t: float) -> str:
    """Couleur de l'échelle pour t entre 0 et 1."""
    stops = PALETTES.get(palette, PALETTES["rouge"])
    t = max(0.0, min(1.0, t or 0.0)) * (len(stops) - 1)
    i = min(int(t), len(stops) - 2)
    f = t - i
    a, b = stops[i], stops[i + 1]
    rgb = [round(int(a[k:k + 2], 16) * (1 - f) + int(b[k:k + 2], 16) * f) for k in (1, 3, 5)]
    return "#" + "".join(f"{x:02x}" for x in rgb)


def _largeur(texte: str, taille: float, gras: bool = False) -> float:
    """Largeur approchée d'un texte en DejaVu Sans (pas besoin d'être exacte)."""
    return len(texte) * taille * (0.66 if gras else 0.6)


def couper(texte: str, max_car: int, max_lignes: int = 3) -> list[str]:
    """Coupe un libellé en lignes d'au plus max_car caractères (mots entiers si possible)."""
    mots, lignes, cur = texte.split(), [], ""
    for m in mots:
        while len(m) > max_car:  # mot trop long : coupé net
            if cur:
                lignes.append(cur)
                cur = ""
            lignes.append(m[:max_car - 1] + "-")
            m = m[max_car - 1:]
        if not cur:
            cur = m
        elif len(cur) + 1 + len(m) <= max_car or (len(m) <= 2 and not m.isalnum()):  # « / », « – » restent en fin de ligne
            cur += " " + m
        else:
            lignes.append(cur)
            cur = m
    if cur:
        lignes.append(cur)
    if len(lignes) > max_lignes:
        lignes = lignes[:max_lignes]
        lignes[-1] = lignes[-1][:max_car - 1].rstrip() + "…"
    return lignes or [""]


def etiquette(entete: dict, max_car: int, max_lignes: int = 3) -> list[str]:
    """« C1 » puis le nom de la classe, comme dans les figures du cours."""
    code = entete.get("court", "")
    code = f"C{code}" if str(code).isdigit() else str(code)
    nom = entete.get("nom")
    return [code] + (couper(nom, max_car, max_lignes) if nom else [])


def _texte(x, y, contenu, taille, ancre="middle", gras=False, couleur_="#000000", extra=""):
    poids = ' font-weight="bold"' if gras else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{taille}" text-anchor="{ancre}" '
            f'fill="{couleur_}"{poids}{extra}>{escape(contenu)}</text>')


def figure_matrice(vue: dict, palette: str = "rouge", theme: Theme = MATPLOTLIB) -> Markup:
    """SVG d'une vue de matrice (voir modele.vue_matrice) : cellules, axes, barre de couleur."""
    fig = vue.get("figure") or {}
    nl, nc = len(vue["lignes"]), len(vue["entetes"])
    n = max(nl, nc, 1)
    s = max(38, min(86, round(620 / n)))           # côté d'une cellule
    ech, encre_1, encre_2 = theme.echelle, theme.encre, theme.encre_2

    def large(texte, taille, gras=False):
        return _largeur(texte, taille, gras) * theme.chasse

    t_nb = round((12 if s >= 80 else 11 if s >= 58 else 10 if s >= 46 else 8.5) * ech, 1)
    t_pc = round(t_nb - ech, 1)
    t_tick, t_axe, t_titre, t_cb = round(11 * ech, 1), round(13 * ech, 1), round(15 * ech, 1), round(12 * ech, 1)

    # étiquettes des lignes (à gauche, alignées à droite) et des colonnes (dessous, centrées)
    et_l = [etiquette(l["entete"], 20 if theme.pastilles else 16, 3 if s >= 52 else 2) for l in vue["lignes"]]
    tc = round(t_tick * 0.92, 1)
    car_col = int((s - 4) / (tc * 0.62 * theme.chasse))
    et_c = [etiquette(e, car_col) for e in vue["entetes"]]
    # colonnes étroites ou noms longs : étiquettes sur une ligne, inclinées à 45° (comme plt.xticks(rotation=45))
    incline = any(max(len(m) for m in (e.get("nom") or "").split() or [""]) > car_col for e in vue["entetes"]) or s < 56
    if incline:
        et_c = [[" ".join(couper(" ".join(etiquette(e, 999, 1)), 30, 1))] for e in vue["entetes"]]
    larg_et_l = max((large(x, t_tick) for e in et_l for x in e), default=20)
    if incline:
        h_et_c = max((large(e[0], tc) for e in et_c), default=20) * 0.71 + tc
    else:
        h_et_c = max((len(e) for e in et_c), default=1) * (tc + 3)

    W, H = nc * s, nl * s
    rep = 18 if theme.pastilles else 8             # place du repère (tiret ou pastille) entre étiquette et matrice
    x0 = round(18 + t_axe + 16 + larg_et_l + rep + 2)   # axe y, puis étiquettes, puis repères
    # titre : coupé s'il dépasse la largeur disponible
    larg_dispo = x0 + W + 130
    car_titre = max(20, int(larg_dispo / (t_titre * 0.66 * theme.chasse)))
    parties = [couper(ligne, car_titre, 3) for ligne in fig.get("titre", [])]
    titre = [x for partie in parties for x in partie]
    h_titre = len(titre) * (t_titre + 5) + (14 if titre else 0)
    y0 = round(14 + h_titre)
    bas_et = y0 + H + rep + h_et_c
    y_axe_x = bas_et + 12 + t_axe
    hauteur = y_axe_x + 14

    # barre de couleur
    cb_h = max(140, round(H * 0.8))
    cb_x, cb_l = x0 + W + 40, 18
    cb_y = y0 + (H - cb_h) / 2
    largeur = cb_x + cb_l + 6 + large("100", t_cb) + 14 + 16 + 14
    largeur = max(largeur, max((large(x, t_titre, True) for x in titre), default=0) + 40)

    out = [f'<svg class="figure-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {largeur:.0f} {hauteur:.0f}" '
           f'width="{largeur:.0f}" height="{hauteur:.0f}" font-family="{theme.police}" role="img" '
           f'aria-label="{escape(" ".join(titre))}">',
           f'<rect width="100%" height="100%" fill="#ffffff"/>']
    if titre:
        out.append(f'<title>{escape(" ".join(titre))}</title>')
    cx_titre = largeur / 2
    for k, ligne in enumerate(titre):
        suite = theme.pastilles and k >= len(parties[0])   # Tallinn : la précision globale passe en second plan
        out.append(_texte(cx_titre, 14 + t_titre + k * (t_titre + 5), ligne, t_titre, gras=not suite,
                          couleur_=encre_2 if suite else encre_1))

    # cellules
    filet = f' stroke="#ffffff" stroke-width="{theme.ecart}"' if theme.ecart else ""
    out.append('<g class="cellules" shape-rendering="crispEdges">')
    for i, l in enumerate(vue["lignes"]):
        for j, c in enumerate(l["cellules"]):
            part = c.get("part") or 0
            x, y = x0 + j * s, y0 + i * s
            fond = couleur(palette, part)
            encre = "#ffffff" if part >= SEUIL_TEXTE_CLAIR else encre_1
            nb, pc = c["t"], f"({fmt(part, 0, pourcent=True)})"
            tn = min(t_nb, (s - 6) / (len(nb) * 0.6 * theme.chasse))
            tp = min(t_pc, (s - 6) / (len(pc) * 0.6 * theme.chasse))
            haut = tn + 2 + tp
            haut_y = y + (s - haut) / 2
            out.append(f'<g class="cel" data-l="{i}" data-c="{j}" data-info="{escape(c.get("info", ""))}">'
                       f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{fond}"{filet}/>'
                       + _texte(x + s / 2, haut_y + tn * 0.8, nb, round(tn, 1), couleur_=encre)
                       + _texte(x + s / 2, haut_y + tn + 2 + tp * 0.8, pc, round(tp, 1), couleur_=encre)
                       + '</g>')
    out.append('</g>')
    if theme.cadre:
        out.append(f'<rect x="{x0}" y="{y0}" width="{W}" height="{H}" fill="none" stroke="{encre_1}" '
                   'stroke-width="0.8"/>')

    def repere(x1, y1, x2, y2):
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{encre_1}" stroke-width="0.8"/>'

    def pastille(x, y, entete):
        return f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" fill="{entete.get("couleur") or "#8A979F"}"/>'

    # graduations et étiquettes des lignes
    for i, lignes in enumerate(et_l):
        cy = y0 + i * s + s / 2
        out.append(pastille(x0 - 16, cy - 5, vue["lignes"][i]["entete"]) if theme.pastilles
                   else repere(x0 - 4, cy, x0, cy))
        h = len(lignes) * (t_tick + 2)
        for k, txt in enumerate(lignes):
            out.append(_texte(x0 - rep - (4 if theme.pastilles else 0), cy - h / 2 + (k + 0.8) * (t_tick + 2), txt, t_tick,
                              ancre="end", gras=theme.pastilles and k == 0, couleur_=encre_1))
    # graduations et étiquettes des colonnes
    for j, lignes in enumerate(et_c):
        cx = x0 + j * s + s / 2
        out.append(pastille(cx - 5, y0 + H + 6, vue["entetes"][j]) if theme.pastilles
                   else repere(cx, y0 + H, cx, y0 + H + 4))
        if incline:
            ya = y0 + H + rep + tc * 0.7
            out.append(_texte(cx + tc * 0.3, ya, lignes[0], tc, ancre="end", couleur_=encre_1,
                              extra=f' transform="rotate(-45 {cx + tc * 0.3:.1f} {ya:.1f})"'))
            continue
        for k, txt in enumerate(lignes):
            out.append(_texte(cx, y0 + H + rep + (k + 0.85) * (tc + 3), txt, tc,
                              gras=theme.pastilles and k == 0, couleur_=encre_1))

    # titres des axes
    if fig.get("axe_x"):
        out.append(_texte(x0 + W / 2, y_axe_x, fig["axe_x"], t_axe, couleur_=encre_2))
    if fig.get("axe_y"):
        ya, xa = y0 + H / 2, 18 + t_axe * 0.8
        out.append(_texte(xa, ya, fig["axe_y"], t_axe, couleur_=encre_2, extra=f' transform="rotate(-90 {xa:.1f} {ya:.1f})"'))

    # barre de couleur : dégradé vertical, 0 en bas, 100 en haut
    stops = PALETTES.get(palette, PALETTES["rouge"])
    gid = f"degrade-{vue.get('nom', 'v')}-{palette}"
    out.append(f'<defs><linearGradient id="{gid}" x1="0" y1="1" x2="0" y2="0">'
               + "".join(f'<stop offset="{k / (len(stops) - 1):.4f}" stop-color="{c}"/>' for k, c in enumerate(stops))
               + '</linearGradient></defs>')
    out.append(f'<rect x="{cb_x}" y="{cb_y:.1f}" width="{cb_l}" height="{cb_h}" fill="url(#{gid})"'
               + (f' stroke="{encre_1}" stroke-width="0.8"/>' if theme.cadre else "/>"))
    for v in range(0, 101, 20):
        yy = cb_y + cb_h * (1 - v / 100)
        if theme.cadre:
            out.append(repere(cb_x + cb_l, f"{yy:.1f}", cb_x + cb_l + 4, f"{yy:.1f}"))
        out.append(_texte(cb_x + cb_l + 7, yy + t_cb * 0.35, str(v), t_cb, ancre="start", couleur_=encre_2))
    if fig.get("barre"):
        xb, yb = cb_x + cb_l + 7 + large("100", t_cb) + 14, cb_y + cb_h / 2
        out.append(_texte(xb, yb, fig["barre"], t_cb, couleur_=encre_2, extra=f' transform="rotate(-90 {xb:.1f} {yb:.1f})"'))
    out.append('</svg>')
    return Markup("".join(out))
