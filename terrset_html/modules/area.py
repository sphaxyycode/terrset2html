"""AREA : surface de chaque catégorie d'une image classée."""

from __future__ import annotations

import re

from .. import modele as M
from ..classes import Classes
from ..langues import T
from ..lecture import Document
from ..nombres import fmt, nombre

UNITES = {
    "hectares": "ha", "square kilometers": "km²", "square meters": "m²", "acres": "acres",
    "square miles": "mi²", "cells": "cellules", "square feet": "pi²", "square yards": "yd²",
}


def analyser(doc: Document, classes: Classes) -> dict:
    h2 = doc.titres()[0] if doc.titres() else ""
    m = re.search(r"Area on file\s*:\s*(.+)", h2, re.I)
    fichier = m.group(1).strip() if m else ""
    r = M.rapport("AREA", T("Surfaces par catégorie (AREA)"),
                  T("Surfaces par catégorie : {fichier}", fichier=fichier) if fichier else T("Surfaces par catégorie"))
    lignes_txt = doc.tableaux()[0].textes() if doc.tableaux() else []
    entete = lignes_txt[0] if lignes_txt else ["Category", "Area"]
    unite_brute = entete[1].strip() if len(entete) > 1 else ""
    unite = T(UNITES.get(unite_brute.lower(), unite_brute))
    corps = [l for l in lignes_txt[1:] if l and nombre(l[0]) is not None]
    valeurs = [nombre(l[1]) or 0 for l in corps]
    total = sum(valeurs)
    maxi = max(valeurs, default=0) or 1
    lignes = []
    for l, v in zip(corps, valeurs):
        ident = l[0].strip()
        legende = l[2].strip() if len(l) > 2 and l[2].strip() else (classes.nom(ident) or "")
        lignes.append([
            M.cellule(nombre(ident), 0, classe=ident, couleur=classes.couleur(ident)),
            M.cellule(legende, texte=legende or "—"),
            M.cellule(v, 2),
            M.cellule(v / total if total else None, 1, pourcent=True, barre=v / maxi, couleur=classes.couleur(ident)),
        ])
    r["sections"].append(M.tableau(
        T("Surface de chaque catégorie"), [
            {"libelle": T("Catégorie"), "num": False}, T("Légende"), T("Surface ({unite})", unite=unite), T("Part")], lignes,
        pied=[[M.cellule("Total", texte="Total"), M.cellule("", texte=T("{a} catégories", a=len(corps))),
               M.cellule(total, 2), M.cellule(1.0, 1, pourcent=True)]],
        note=T("Dans l'export, la colonne Légende n'est remplie que pour certaines catégories.")
        if any(len(l) < 3 or not l[2].strip() for l in corps) else ""))
    r["chiffres"].append(M.chiffre(T("Surface totale"), f"{fmt(total, 0 if total >= 100 else 2)} {unite}",
                                   T("{a} km²", a=fmt(total / 100, 1)) if unite == "ha" else "", T("calculé")))
    r["chiffres"].append(M.chiffre(T("Catégories"), str(len(corps)), ""))
    if corps:
        k = valeurs.index(max(valeurs))
        ident = corps[k][0].strip()
        nom = (corps[k][2].strip() if len(corps[k]) > 2 else "") or classes.nom(ident) or ""
        r["chiffres"].append(M.chiffre(T("Catégorie la plus étendue"), f"{ident}" + (f" · {nom}" if nom else ""),
                                       T("{a} de la surface", a=fmt(valeurs[k] / total, 1, pourcent=True)), T("calculé")))
    if fichier:
        r["sous_titre"] = T("Image classée : {fichier} · unité : {a}", fichier=fichier, a=unite_brute.lower() or '?')
    return r
