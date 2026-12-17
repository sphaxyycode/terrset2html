"""PCA (dont le mode T des séries temporelles) : variance expliquée et chargements."""

from __future__ import annotations

from markupsafe import Markup, escape

from .. import modele as M
from ..classes import PALETTE_TALLINN
from ..classes import Classes
from ..langues import T
from ..lecture import Document
from ..nombres import fmt, fmt_pc, nombre


def courbe_svg(etiquettes: list[str], series: dict[str, list[float]], titre_y: str) -> Markup:
    """Petit graphique en lignes, en SVG autonome (pas de bibliothèque)."""
    L, H, g, d, h, b = 920, 340, 56, 16, 16, 64
    n = len(etiquettes)
    toutes = [v for s in series.values() for v in s if v is not None]
    if not n or not toutes:
        return Markup("")
    vmin, vmax = min(toutes + [0.0]), max(toutes + [0.0])
    if vmax == vmin:
        vmax = vmin + 1
    x = lambda i: g + (L - g - d) * (i / max(n - 1, 1))  # noqa: E731
    y = lambda v: h + (H - h - b) * (1 - (v - vmin) / (vmax - vmin))  # noqa: E731
    p = [f'<svg class="courbe" viewBox="0 0 {L} {H}" role="img" aria-label="{escape(titre_y)}">']
    # grille horizontale
    pas = (vmax - vmin) / 4
    for k in range(5):
        v = vmin + k * pas
        p.append(f'<line x1="{g}" x2="{L - d}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grille"/>'
                 f'<text x="{g - 6}" y="{y(v) + 4:.1f}" class="axe" text-anchor="end">{escape(fmt(v, 2))}</text>')
    if vmin < 0 < vmax:
        p.append(f'<line x1="{g}" x2="{L - d}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="zero"/>')
    # étiquettes de l'axe x (une sur k)
    k = max(1, n // 12)
    for i in range(0, n, k):
        p.append(f'<text x="{x(i):.1f}" y="{H - b + 16}" class="axe" text-anchor="end" '
                 f'transform="rotate(-35 {x(i):.1f} {H - b + 16})">{escape(etiquettes[i])}</text>')
    couleurs = PALETTE_TALLINN
    for s, (nom, vals) in enumerate(series.items()):
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(vals) if v is not None)
        p.append(f'<polyline points="{pts}" fill="none" stroke="{couleurs[s % len(couleurs)]}" '
                 f'stroke-width="1.8" data-serie="{escape(nom)}"><title>{escape(nom)}</title></polyline>')
    p.append(f'<text x="14" y="{h + (H - h - b) / 2:.0f}" class="axe" transform="rotate(-90 14 {h + (H - h - b) / 2:.0f})" '
             f'text-anchor="middle">{escape(titre_y)}</text>')
    p.append("</svg>")
    legende = "".join(f'<span><i style="background:{couleurs[s % len(couleurs)]}"></i>{escape(nom)}</span>'
                      for s, nom in enumerate(series))
    return Markup("".join(p) + f'<div class="legende-courbe">{legende}</div>')


def analyser(doc: Document, classes: Classes) -> dict:
    r = M.rapport("PCA", T("Analyse en composantes principales (PCA)"), T("Analyse en composantes principales"))
    tabs = doc.tableaux()
    mode = ""
    for tab in tabs:
        lignes = tab.textes()
        tete = lignes[0][0].upper() if lignes and lignes[0] else ""
        if "COMPONENT" in tete:
            mode = tete.replace("COMPONENT", "").strip()
            comps = lignes[0][1:]
            var = next((l[1:] for l in lignes if "VAR" in l[0].upper()), [])
            vp = next((l[1:] for l in lignes if "EIGEN" in l[0].upper()), [])
            cumul, rows = 0.0, []
            for k, c in enumerate(comps):
                v = nombre(var[k]) if k < len(var) else None
                cumul += v or 0
                rows.append([M.cellule(c, texte=c.replace(" ", "")), M.cellule(v, 2),
                             M.cellule(cumul, 2), M.cellule(nombre(vp[k]) if k < len(vp) else None, 1)])
            r["sections"].append(M.tableau(T("Variance expliquée par composante"),
                                           [T("Composante"), T("% de variance"), T("% cumulé"), T("Valeur propre")], rows,
                                           note=T("Le % cumulé est calculé par terrset2html.")))
            vals = [nombre(x) for x in var]
            if vals and vals[0] is not None:
                r["chiffres"].append(M.chiffre(T("Variance de C1"), fmt_pc(vals[0], 1), T("première composante")))
            if len(vals) > 1 and None not in vals[:2]:
                r["chiffres"].append(M.chiffre("C1 + C2", fmt_pc(vals[0] + vals[1], 1), T("variance cumulée"), T("calculé")))
            r["chiffres"].append(M.chiffre(T("Composantes"), str(len(comps)), T("dans l'export")))
        elif "LOADING" in tete:
            comps = [c.replace(" ", "") for c in lignes[0][1:]]
            etiq = [l[0] for l in lignes[1:] if l]
            series = {c: [nombre(l[k + 1]) if k + 1 < len(l) else None for l in lignes[1:]] for k, c in enumerate(comps)}
            r["sections"].append({"type": "courbe", "titre": T("Chargements des composantes"), "id": "chargements",
                                  "svg": courbe_svg(etiq, series, T("Chargement")),
                                  "note": T("Corrélation de chaque image (ligne de l'export) avec chaque composante. "
                                            "En mode T, l'axe horizontal suit l'ordre des dates.")})
            sec = M.tableau_brut(T("Tableau des chargements"), lignes)
            sec["replie"] = True
            r["sections"].append(sec)
            r["chiffres"].append(M.chiffre(T("Images en entrée"), str(len(etiq)), T("de {a} à {b}", a=etiq[0], b=etiq[-1]) if etiq else ""))
        else:
            r["sections"].append(M.tableau_brut(T("Tableau {a}", a=tete.title()), lignes))
    if mode:
        lisible = {"T-MODE": T("mode T"), "S-MODE": T("mode S")}.get(mode.upper(), mode.lower())
        r["titre"] = T("Analyse en composantes principales, {lisible}", lisible=lisible)
        r["sous_titre"] = T("Mode T : les composantes résument l'évolution dans le temps d'une série d'images")\
            if "T-MODE" in mode.upper() else ""
    return r
