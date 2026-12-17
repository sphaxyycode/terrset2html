"""CROSSTAB : tableau croisé de deux images classées (matrice de changement)."""

from __future__ import annotations

import re

from .. import modele as M
from ..classes import Classes
from ..langues import T
from ..lecture import Document
from ..nombres import fmt, nombre

_USING = re.compile(r"Using (.+?) \(columns\)\s*v\.?s\.?\s*(.+?) \(rows\)", re.I)
_CREE = re.compile(r"Created:\s*([^)]+)\)", re.I)
_STAT = {
    "chi2": re.compile(r"Chi-square\s*=\s*([\d.]+)", re.I),
    "ddl": re.compile(r"\bdf\s*=\s*([\d.]+)", re.I),
    "p": re.compile(r"P-Level\s*=\s*([\d.]+)", re.I),
    "v": re.compile(r"Cramer's V\s*=\s*([\d.]+)", re.I),
    "kappa": re.compile(r"Overall Kappa\s*[:=]\s*(-?[\d.]+)", re.I),
}


def lire_tableau_croise(tab):
    lignes = tab.textes()
    entete = lignes[0]
    fin = [i for i, x in enumerate(entete) if x.strip().lower() == "total"]
    i_total = fin[0] if fin else len(entete)
    cats_c = entete[1:i_total]
    cats_l, V = [], []
    for l in lignes[1:]:
        if not l or l[0].strip().lower() == "total" or nombre(l[0]) is None:
            continue
        cats_l.append(l[0].strip())
        V.append([nombre(x) or 0 for x in l[1:1 + len(cats_c)]])
    return cats_l, cats_c, V


def analyser(doc: Document, classes: Classes) -> dict:
    tout = " ".join(doc.titres() + doc.paragraphes())
    m = _USING.search(tout)
    img_c, img_l = (m.group(1).strip(), m.group(2).strip()) if m else (T("image 1"), T("image 2"))
    cree = _CREE.search(tout)
    r = M.rapport("CROSSTAB", T("Tableau croisé (CROSSTAB)"),
                  T("Tableau croisé : {img_c} et {img_l}", img_c=img_c, img_l=img_l),
                  T("1re image : {img_c} (colonnes de TerrSet) · 2e image : {img_l} (lignes)",
                    img_c=img_c, img_l=img_l)
                  + (T(" · créé le {a}", a=cree.group(1).strip()) if cree else ""))
    stats = {k: (float(x.group(1)) if (x := p.search(doc.texte_complet)) else None) for k, p in _STAT.items()}
    tabs = doc.tableaux()
    cats_l, cats_c, V = lire_tableau_croise(tabs[0])
    total = sum(sum(l) for l in V)
    tot_c = [sum(V[i][j] for i in range(len(cats_l))) for j in range(len(cats_c))]
    tot_l = [sum(l) for l in V]
    meme = sum(V[i][j] for i, a in enumerate(cats_l) for j, b in enumerate(cats_c) if a == b)

    r["chiffres"].append(M.chiffre(T("Pixels comparés"), fmt(total), T("{a} × {b} catégories", a=len(cats_c), b=len(cats_l)), T("calculé")))
    r["chiffres"].append(M.chiffre(T("Même catégorie dans les deux images"), fmt(meme / total if total else None, 1, pourcent=True),
                                   T("diagonale du tableau (pertinent si les légendes sont identiques)"), T("calculé")))
    if stats["kappa"] is not None:
        r["chiffres"].append(M.chiffre(T("Kappa global"), fmt(stats["kappa"], 4), T("accord entre les deux images")))
    if stats["v"] is not None:
        r["chiffres"].append(M.chiffre(T("V de Cramér"), fmt(stats["v"], 4),
                                       T("χ² = {a}, ddl = {b}, p = {c}",
                                         a=fmt(stats['chi2'], 0), b=fmt(stats['ddl'], 0), c=fmt(stats['p'], 4))
                                       if stats["chi2"] is not None else ""))

    C = lambda x: M.cellule(x, 0)  # noqa: E731
    titre_fig = [T("Tableau croisé – {img_c} vs {img_l}", img_c=img_c, img_l=img_l)]
    stats_fig = []
    if total and cats_l == cats_c:
        stats_fig.append(T("Même catégorie = {a}", a=fmt(meme / total, 1, pourcent=True)))
    if stats["kappa"] is not None:
        stats_fig.append(T("Kappa = {a}", a=fmt(stats['kappa'], 3)))
    if stats_fig:
        titre_fig.append(" · ".join(stats_fig))
    depart, arrivee = T("Catégorie dans {img_c}", img_c=img_c), T("Catégorie dans {img_l}", img_l=img_l)
    barre = T("% de la catégorie de {img_c}", img_c=img_c)
    Vt = [list(x) for x in zip(*V)]
    vue_de = M.vue_matrice(
        "de-vers", T("Lignes = {img_c} (de → vers), part de chaque catégorie de départ", img_c=img_c),
        img_c, img_l,
        cats_c, cats_l, Vt, classes, part_par="ligne",
        colonnes_fin=[("Total", [C(x) for x in tot_c])],
        lignes_fin=[("Total", [C(x) for x in tot_l] + [C(total)])],
        figure={"titre": titre_fig, "axe_y": depart, "axe_x": arrivee, "barre": barre})
    vue = M.vue_matrice(
        "terrset", T("Lignes = {img_l} (comme TerrSet), part de chaque catégorie de {img_c}", img_l=img_l, img_c=img_c),
        img_l, img_c,
        cats_l, cats_c, V, classes, part_par="colonne",
        colonnes_fin=[("Total", [C(x) for x in tot_l])],
        lignes_fin=[("Total", [C(x) for x in tot_c] + [C(total)])],
        figure={"titre": titre_fig, "axe_y": arrivee, "axe_x": depart, "barre": barre})
    r["sections"].append(M.matrice(
        T("Tableau croisé des pixels"), [vue_de, vue], palette="vert",
        note=T("Chaque cellule donne le nombre de pixels et sa part de la catégorie de départ ({img_c}). "
               "Survolez une cellule pour le détail.", img_c=img_c)))

    # liste des changements, du plus grand au plus petit
    flux = []
    for i, a in enumerate(cats_l):
        for j, b in enumerate(cats_c):
            if a != b and V[i][j] > 0:
                flux.append((b, a, V[i][j], V[i][j] / total if total else 0, V[i][j] / tot_c[j] if tot_c[j] else 0))
    flux.sort(key=lambda x: -x[2])
    lignes = [[M.cellule(nombre(b), 0, classe=b, couleur=classes.couleur(b), texte=classes.libelle(b)),
               M.cellule(nombre(a), 0, classe=a, couleur=classes.couleur(a), texte=classes.libelle(a)),
               M.cellule(v, 0), M.cellule(p, 2, pourcent=True), M.cellule(q, 1, pourcent=True)]
              for b, a, v, p, q in flux]
    r["sections"].append(M.tableau(
        T("Changements de catégorie (hors diagonale)"),
        [{"libelle": T("De ({img_c})", img_c=img_c), "num": False},
         {"libelle": T("Vers ({img_l})", img_l=img_l), "num": False},
         T("Pixels"), T("Part de l'image"), T("Part de la catégorie de départ")], lignes,
        note=T("Triez les colonnes pour retrouver les principaux échanges entre catégories.")))
    if len(tabs) > 1:
        sec = M.tableau_brut(T("Tableau croisé en proportions (TerrSet)"), tabs[1].textes())
        sec["replie"] = True
        r["sections"].append(sec)
    return r
