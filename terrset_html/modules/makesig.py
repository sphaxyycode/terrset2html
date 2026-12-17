"""MAKESIG : taille des échantillons d'entraînement par classe."""

from __future__ import annotations

from .. import modele as M
from ..classes import Classes
from ..langues import T
from ..lecture import Document
from ..nombres import fmt, nombre


def analyser(doc: Document, classes: Classes) -> dict:
    r = M.rapport("MAKESIG", T("Signatures spectrales (MAKESIG)"), T("Signatures : échantillons d'entraînement"))
    tabs = doc.tableaux()
    lignes_txt = tabs[0].textes() if tabs else []
    corps = [l for l in lignes_txt if l and nombre(l[0]) is not None and len(l) >= 3]
    # MAKESIG ajoute parfois le rapport à la suite du précédent : on retire les doublons exacts
    vues, uniques = set(), []
    for l in corps:
        cle = tuple(l)
        if cle not in vues:
            vues.add(cle)
            uniques.append(l)
    if len(uniques) < len(corps):
        r["avertissements"].append(
            T("{a} lignes répétées dans l'export (rapports successifs ajoutés au même fichier) "
              "ont été retirées.", a=len(corps) - len(uniques)))
    uniques.sort(key=lambda l: nombre(l[0]))
    tailles = [nombre(l[2]) or 0 for l in uniques]
    maxi = max(tailles, default=0) or 1
    lignes = []
    for l, n in zip(uniques, tailles):
        ident = l[0]
        nom = l[1]
        mini = nombre(l[3]) if len(l) > 3 else None
        ok = l[4].strip().lower() if len(l) > 4 else ""
        lignes.append([
            M.cellule(nombre(ident), 0, classe=ident, couleur=classes.couleur(ident)),
            M.cellule(nom, texte=classes.nom(ident) or nom),
            M.cellule(n, 0, barre=n / maxi, couleur=classes.couleur(ident)),
            M.cellule(mini, 0),
            M.cellule(ok, texte={"yes": T("oui"), "no": T("non")}.get(ok, ok), alerte=(ok == "no")),
        ])
    r["sections"].append(M.tableau(
        T("Échantillons par classe"), [
            {"libelle": T("Classe"), "num": False}, T("Nom"), T("Pixels d'entraînement"),
            T("Taille minimale requise"), T("Minimum atteint")],
        lignes, pied=[[M.cellule("Total", texte="Total"), M.cellule("", texte=T("{a} classes", a=len(uniques))),
                       M.cellule(sum(tailles), 0), M.cellule("", texte=""), M.cellule("", texte="")]]))
    total = sum(tailles)
    atteints = sum(1 for l in uniques if len(l) > 4 and l[4].strip().lower() == "yes")
    r["chiffres"].append(M.chiffre(T("Classes"), str(len(uniques)), ""))
    r["chiffres"].append(M.chiffre(T("Pixels d'entraînement"), fmt(total), T("toutes classes"), T("calculé")))
    if uniques:
        k = tailles.index(min(tailles))
        r["chiffres"].append(M.chiffre(T("Plus petit échantillon"), fmt(tailles[k]),
                                       T("classe {a} ({b})", a=uniques[k][0], b=classes.nom(uniques[k][0]) or uniques[k][1])))
        r["chiffres"].append(M.chiffre(T("Taille minimale atteinte"), f"{atteints} / {len(uniques)}", T("classes"), T("calculé")))
    return r
