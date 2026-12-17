"""ERRMAT : matrice de confusion, erreurs d'omission et de commission, Kappa."""

from __future__ import annotations

import re

from .. import modele as M
from ..calculs import indicateurs_matrice
from ..classes import Classes
from ..langues import T
from ..lecture import Document
from ..nombres import fmt, fmt_pc, nombre

_TITRE = re.compile(r"Error Matrix Analysis of (.+?) \(columns\s*:\s*truth\) against (.+?) \(rows\s*:\s*mapped\)", re.I)
_IC = re.compile(r"(\d+)% Confidence Interval\s*=\s*\+/-\s*([\d.]+)\s*\(\s*([\d.]+)\s*-\s*([\d.]+)\s*\)", re.I)
_KAPPA = re.compile(r"Overall Kappa\s*[=:]\s*(-?[\d.]+)", re.I)


def lire_matrice(tab) -> dict:
    """Extrait catégories, effectifs, totaux et erreurs du tableau principal d'ERRMAT."""
    lignes = tab.textes()
    entete = lignes[0]
    fin = [i for i, x in enumerate(entete) if x.lower() == "total"]
    i_total = fin[0] if fin else len(entete)
    cats_c = [x for x in entete[1:i_total]]
    nc = len(cats_c)
    cats_l, valeurs, err_c = [], [], []
    tot_c, err_o, err_globale = None, None, None
    for l in lignes[1:]:
        tete = l[0].strip().lower()
        if tete == "total":
            tot_c = [nombre(x) for x in l[1:1 + nc]]
        elif tete.startswith("erroro"):
            err_o = [nombre(x) for x in l[1:1 + nc]]
            restes = [nombre(x) for x in l[1 + nc:] if nombre(x) is not None]
            err_globale = restes[-1] if restes else None
        elif l[0].strip():
            cats_l.append(l[0].strip())
            valeurs.append([nombre(x) or 0 for x in l[1:1 + nc]])
            err_c.append(nombre(l[1 + nc + 1]) if len(l) > 1 + nc + 1 else None)
    return {"cats_l": cats_l, "cats_c": cats_c, "valeurs": valeurs, "err_c": err_c,
            "err_o": err_o, "tot_c": tot_c, "err_globale": err_globale}


def analyser(doc: Document, classes: Classes) -> dict:
    h2 = next((t for t in doc.titres() if _TITRE.search(t)), doc.titres()[0] if doc.titres() else "")
    m = _TITRE.search(h2)
    verite, carte = (m.group(1), m.group(2)) if m else (T("vérité"), T("carte"))
    r = M.rapport("ERRMAT", T("Matrice de confusion (ERRMAT)"),
                  T("Matrice de confusion : {carte} contre {verite}", carte=carte, verite=verite),
                  T("Carte classée : {carte} · vérité terrain : {verite}", carte=carte, verite=verite))
    tabs = doc.tableaux()
    mat = lire_matrice(tabs[0])
    cats_l, cats_c, V = mat["cats_l"], mat["cats_c"], mat["valeurs"]
    carre = cats_l == cats_c
    ind = indicateurs_matrice(V) if carre else None

    # ----- indicateurs lus dans l'export
    texte = doc.texte_complet
    km = _KAPPA.search(texte)
    kappa = float(km.group(1)) if km else None
    ics = [(int(a), float(b), float(c), float(d)) for a, b, c, d in _IC.findall(texte)]
    err = mat["err_globale"]
    pg = 1 - err if err is not None else (ind["precision_globale"] if ind else None)

    if err is not None and ind and abs((1 - err) - ind["precision_globale"]) > 5e-4:
        r["avertissements"].append(T("La précision globale recalculée depuis la matrice diffère de celle de TerrSet."))

    ic95 = next((x for x in ics if x[0] == 95), None)
    r["chiffres"].append(M.chiffre(
        T("Précision globale"), fmt(pg, 1, pourcent=True) if pg is not None else "—",
        (T("IC à 95 % : {a} – {b}",
           a=fmt(1 - ic95[3], 1, pourcent=True), b=fmt(1 - ic95[2], 1, pourcent=True)) if ic95 else ""),
        T("TerrSet (1 − erreur globale)") if err is not None else T("calculée")))
    if kappa is not None:
        r["chiffres"].append(M.chiffre(T("Kappa global"), fmt(kappa, 3), T("accord au-delà du hasard"), "TerrSet"))
    if ind and ind["f1_macro"] is not None:
        r["chiffres"].append(M.chiffre(T("F1 macro"), fmt(ind["f1_macro"], 3), T("moyenne des F1 par classe"), T("calculé")))
    total = sum(sum(l) for l in V)
    r["chiffres"].append(M.chiffre(T("Pixels de validation"), fmt(total), T("{a} classes", a=len(cats_c)), T("calculé")))

    # ----- matrice : lignes = vérité (comme les figures de cours et le rapport Tallinn), puis sens de TerrSet
    tot_l = [sum(l) for l in V]
    tot_c = [sum(V[i][j] for i in range(len(cats_l))) for j in range(len(cats_c))]
    pc = lambda x: M.cellule(x, 1, pourcent=True)  # noqa: E731
    titre_fig = [T("Matrice de confusion – {carte} vs vérité terrain ({verite})", carte=carte, verite=verite)]
    if pg is not None:
        titre_fig.append(T("Précision globale = {a}", a=fmt(pg, 1, pourcent=True)))
    reelle, predite = T("Classe réelle (vérité terrain)"), T("Classe prédite ({carte})", carte=carte)
    Vt = [list(x) for x in zip(*V)]
    vue_verite = M.vue_matrice(
        "verite", T("Lignes = vérité terrain, part de chaque classe réelle"),
        T("Vérité ({verite})", verite=verite), T("Carte ({carte})", carte=carte),
        cats_c, cats_l, Vt, classes, part_par="ligne",
        colonnes_fin=[("Total", [M.cellule(x, 0) for x in tot_c]),
                      (T("Erreur d'omission"), [pc(x) for x in (mat["err_o"] or [None] * len(cats_c))])],
        lignes_fin=[("Total", [M.cellule(x, 0) for x in tot_l] + [M.cellule(total, 0), M.cellule("", texte="")]),
                    (T("Erreur de commission"), [pc(x) for x in mat["err_c"]] + [M.cellule("", texte=""), pc(err)])],
        figure={"titre": titre_fig, "axe_y": reelle, "axe_x": predite, "barre": T("% de la classe réelle")})
    vue_terrset = M.vue_matrice(
        "terrset", T("Lignes = carte (comme TerrSet), part de chaque classe réelle"),
        T("Carte ({carte})", carte=carte), T("Vérité ({verite})", verite=verite),
        cats_l, cats_c, V, classes, part_par="colonne",
        colonnes_fin=[("Total", [M.cellule(x, 0) for x in tot_l]),
                      (T("Erreur de commission"), [pc(x) for x in mat["err_c"]])],
        lignes_fin=[("Total", [M.cellule(x, 0) for x in tot_c] + [M.cellule(total, 0), M.cellule("", texte="")]),
                    (T("Erreur d'omission"), [pc(x) for x in (mat["err_o"] or [None] * len(cats_c))]
                     + [M.cellule("", texte=""), pc(err)])],
        figure={"titre": titre_fig, "axe_y": predite, "axe_x": reelle, "barre": T("% de la classe réelle")})
    r["sections"].append(M.matrice(
        T("Matrice de confusion"), [vue_verite, vue_terrset], palette="rouge",
        note=T("Chaque cellule donne l'effectif et sa part de la classe réelle ; la diagonale correspond aux pixels "
             "bien classés. Survolez une cellule pour le détail. Le tableau détaillé ajoute les totaux et les "
             "erreurs d'omission et de commission de TerrSet.")))

    # ----- précisions par classe
    kia = []
    for t in tabs[1:3]:
        kia.append({l[0]: nombre(l[1]) for l in t.textes()[1:] if len(l) > 1})
    titres_kia = [t for t in doc.titres(4)]
    if carre:
        lignes = []
        for k, c in enumerate(cats_c):
            eo = mat["err_o"][k] if mat["err_o"] else None
            ec = mat["err_c"][k] if mat["err_c"] else None
            pa = 1 - eo if eo is not None else ind["pa"][k]
            ua = 1 - ec if ec is not None else ind["ua"][k]
            f1 = 2 * pa * ua / (pa + ua) if pa is not None and ua is not None and pa + ua > 0 else None
            ligne = [M.cellule(c, classe=c, couleur=classes.couleur(c), texte=classes.libelle(c)),
                     M.cellule(tot_c[k], 0),
                     M.cellule(pa, 1, pourcent=True, jauge=pa), M.cellule(ua, 1, pourcent=True, jauge=ua),
                     M.cellule(f1, 3)]
            for d in kia:
                ligne.append(M.cellule(d.get(c), 3))
            lignes.append(ligne)
        cols = [T("Classe"), T("Pixels de vérité"), T("Précision producteur"), T("Précision utilisateur"), "F1"]
        for t in titres_kia[:len(kia)]:
            mref = re.search(r"Using (.+?) as the reference", t, re.I)
            ref = mref.group(1) if mref else t.strip(" .")
            role = T("carte") if ref == carte else T("vérité") if ref == verite else ref
            cols.append({"libelle": T("KIA ({role} en référence)", role=role), "num": True})
        pied = [[M.cellule(T("Ensemble"), texte=T("Ensemble")), M.cellule(total, 0),
                 M.cellule(pg, 1, pourcent=True, texte=T("PG {a}", a=fmt(pg, 1, pourcent=True))),
                 M.cellule("", texte=""),
                 M.cellule(ind["f1_macro"], 3, texte=T("macro {a}", a=fmt(ind['f1_macro'], 3)))]
                + ([M.cellule(kappa, 3, texte=T("Kappa {a}", a=fmt(kappa, 3)))] + [M.cellule("", texte="")] * (len(kia) - 1)
                   if kia else [])]
        r["sections"].append(M.tableau(
            T("Précisions par classe"), cols, lignes, pied=pied,
            note=T("Précision producteur = 1 − erreur d'omission ; précision utilisateur = 1 − erreur de commission "
                 "(valeurs de TerrSet). F1 = moyenne harmonique des deux, calculée par terrset2html. "
                 "Le KIA par classe est celui de l'export.")))
    if ics:
        lignes = [[M.cellule(fmt_pc(n, 0).replace("\u00a0", " "), texte=fmt_pc(n, 0)), M.cellule(b, 4),
                   M.cellule(c, 4), M.cellule(d, 4),
                   M.cellule(1 - d, 1, pourcent=True, texte=f"{fmt(1 - d, 1, pourcent=True)} – {fmt(1 - c, 1, pourcent=True)}")]
                  for n, b, c, d in ics]
        r["sections"].append(M.tableau(
            T("Intervalles de confiance de l'erreur globale"),
            [T("Niveau"), T("± (proportion)"), T("Erreur min."), T("Erreur max."), T("Précision globale correspondante")],
            lignes, triable=False))
    return r
