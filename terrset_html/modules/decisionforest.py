"""DECISIONFOREST : paramètres de la forêt aléatoire et précision hors sac (OOB)."""

from __future__ import annotations

import re

from .. import modele as M
from ..classes import Classes
from ..langues import T
from ..lecture import Document
from ..nombres import fmt, fmt_pc, nombre

LIBELLES = {
    "training site file": "Fichier d'entraînement",
    "number of trees": "Nombre d'arbres",
    "number of variables at split": "Variables tirées à chaque nœud",
    "out of bag (oob) accuracy": "Précision hors sac (OOB)",
    "out of bag (oob) skill": "Score hors sac (OOB skill)",
    "input files": "Fichiers d'entrée",
    "parameters and performance": "Paramètres et performance",
}


def traduire(t: str) -> str:
    m = re.match(r"independent variable (\d+)", t, re.I)
    if m:
        return T("Variable explicative {a}", a=m.group(1))
    return T(LIBELLES.get(t.strip().lower(), t))


def analyser(doc: Document, classes: Classes) -> dict:
    r = M.rapport("DECISIONFOREST", T("Forêt aléatoire (DECISIONFOREST)"), T("Forêt aléatoire : modèle et performance"))
    titres = doc.titres(4)
    paires = {}
    variables = []
    for k, tab in enumerate(doc.tableaux()):
        items = [(l[0], l[1]) for l in tab.textes() if len(l) >= 2]
        titre = traduire(titres[k]) if k < len(titres) else T("Tableau {a}", a=k + 1)
        for a, b in items:
            paires[a.strip().lower()] = b
            if re.match(r"independent variable", a, re.I):
                variables.append(b)
        autres = [(traduire(a), b) for a, b in items if not re.match(r"independent variable", a, re.I)]
        if variables and k == 0:
            r["sections"].append(M.tableau(
                T("Variables explicatives"), [{"libelle": T("N°"), "num": False}, T("Variable")],
                [[M.cellule(i + 1, 0), M.cellule(v, texte=v)] for i, v in enumerate(variables)]))
        if autres:
            r["sections"].append(M.parametres(titre, autres))

    acc = paires.get("out of bag (oob) accuracy")
    skill = paires.get("out of bag (oob) skill")
    arbres = paires.get("number of trees")
    mtry = paires.get("number of variables at split")
    if acc:
        r["chiffres"].append(M.chiffre(T("Précision hors sac (OOB)"), fmt_pc(nombre(acc), 2),
                                       T("évaluée sur les pixels laissés de côté par chaque arbre")))
    if skill:
        r["chiffres"].append(M.chiffre(T("OOB skill"), fmt(nombre(skill), 4), T("précision corrigée du hasard")))
    if arbres:
        r["chiffres"].append(M.chiffre(T("Arbres"), fmt(nombre(arbres), 0),
                                       T("{a} variables par nœud", a=fmt(nombre(mtry), 0)) if mtry else ""))
    if variables:
        r["chiffres"].append(M.chiffre(T("Variables explicatives"), str(len(variables)),
                                       ", ".join(variables[:6]) + ("…" if len(variables) > 6 else "")))
    entr = paires.get("training site file")
    if entr:
        r["sous_titre"] = T("Fichier d'entraînement : {entr}", entr=entr)
    return r
