"""Modèle intermédiaire entre la lecture et l'affichage.

Un rapport est un dictionnaire simple (sérialisable en JSON) :
module, titre, sous-titre, chiffres clés et sections (tableau, matrice,
paramètres, courbe, texte). Les gabarits Jinja2 ne font que l'afficher ;
les figures des matrices sont dessinées par figure.py.
"""

from __future__ import annotations

import re
import unicodedata

from .classes import Classes
from .langues import T
from .nombres import decimales_auto, fmt, nombre


def ident_html(texte: str) -> str:
    """« Tableau croisé des pixels » → « tableau-croise-des-pixels » (sert aussi aux noms de fichiers)."""
    sans_accents = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sans_accents.lower()).strip("-") or "t"


def rapport(module: str, libelle_module: str, titre: str, sous_titre: str = "") -> dict:
    return {
        "module": module,
        "module_libelle": libelle_module,
        "titre": titre,
        "sous_titre": sous_titre,
        "chiffres": [],
        "sections": [],
        "avertissements": [],
        "fichier": "",
        "classes_source": None,
    }


def chiffre(libelle: str, valeur: str, detail: str = "", origine: str = "TerrSet") -> dict:
    # espace insécable normale dans les grands chiffres (l'espace fine y est presque invisible)
    return {"libelle": libelle, "valeur": valeur.replace("\u202f", "\u00a0"), "detail": detail, "origine": origine}


def cellule(v, decimales: int | None = None, pourcent: bool = False, classe=None,
            texte: str | None = None, **extra) -> dict:
    """Cellule de tableau : texte affiché (t) et valeur brute (v) pour le tri et le CSV."""
    if isinstance(v, str) and texte is None:
        n = nombre(v)
        if n is None:
            c = {"t": v, "v": v}
        else:
            c = {"t": fmt(n, decimales, pourcent), "v": n}
    else:
        c = {"t": texte if texte is not None else fmt(v, decimales, pourcent), "v": v}
    if classe is not None:
        c["classe"] = str(classe)
    c.update(extra)
    return c


def entete_classe(ident, classes: Classes) -> dict:
    return {"t": classes.libelle(ident), "court": str(ident), "nom": classes.nom(ident),
            "classe": str(ident), "couleur": classes.couleur(ident)}


def tableau(titre: str, colonnes: list, lignes: list, pied: list | None = None,
            note: str = "", triable: bool = True, id_: str | None = None) -> dict:
    cols = [c if isinstance(c, dict) else {"libelle": c} for c in colonnes]
    # une colonne est numérique si toutes ses valeurs le sont
    for j, col in enumerate(cols):
        if "num" not in col:
            vals = [l[j]["v"] for l in lignes if j < len(l)]
            col["num"] = bool(vals) and all(isinstance(v, (int, float)) for v in vals if v not in (None, ""))
    return {"type": "tableau", "titre": titre, "id": id_ or ident_html(titre),
            "colonnes": cols, "lignes": lignes, "pied": pied or [], "note": note, "triable": triable}


def tableau_brut(titre: str, lignes_txt: list[list[str]], entete: bool = True, note: str = "") -> dict:
    """Tableau lu tel quel (module générique ou tableau secondaire)."""
    if not lignes_txt:
        return {"type": "texte", "titre": titre, "paragraphes": [T("(tableau vide)")]}
    largeur = max(len(l) for l in lignes_txt)
    lignes_txt = [l + [""] * (largeur - len(l)) for l in lignes_txt]
    if entete:
        cols, corps = lignes_txt[0], lignes_txt[1:]
    else:
        cols, corps = [T("Colonne {a}", a=i + 1) for i in range(largeur)], lignes_txt
    # décimales homogènes par colonne
    decs = []
    for j in range(largeur):
        decs.append(decimales_auto([nombre(l[j]) for l in corps if nombre(l[j]) is not None]))
    lignes = [[cellule(x, decs[j]) for j, x in enumerate(l)] for l in corps]
    return tableau(titre, cols, lignes, note=note)


def parametres(titre: str, items: list[tuple[str, str]]) -> dict:
    return {"type": "parametres", "titre": titre, "id": ident_html(titre), "items": items}


def texte(titre: str, paragraphes: list[str]) -> dict:
    return {"type": "texte", "titre": titre, "paragraphes": paragraphes}


def matrice(titre: str, vues: list[dict], note: str = "", id_: str | None = None,
            palette: str = "rouge") -> dict:
    """Matrice affichée en figure (carte de chaleur) et en tableau détaillé ; palette : voir figure.PALETTES."""
    return {"type": "matrice", "titre": titre, "id": id_ or ident_html(titre), "vues": vues, "note": note,
            "palette": palette}


def vue_matrice(nom: str, libelle: str, axe_lignes: str, axe_colonnes: str,
                cats_lignes: list, cats_colonnes: list, valeurs: list[list[float]],
                classes: Classes, part_par: str = "colonne",
                colonnes_fin: list[tuple[str, list]] | None = None,
                lignes_fin: list[tuple[str, list]] | None = None,
                decimales: int = 0, figure: dict | None = None) -> dict:
    """Prépare une vue de matrice (part de chaque cellule, info-bulle, totaux).

    part_par : « ligne » ou « colonne », total de référence de la part (et de la couleur) d'une cellule.
    colonnes_fin : [(libellé, [cellule par ligne])] ; lignes_fin : [(libellé, [cellules])].
    figure : {"titre": [lignes], "axe_x": …, "axe_y": …, "barre": libellé de la barre de couleur}.
    """
    modele_info = (T("{axe_lignes} : {a} · {axe_colonnes} : {b} · {c} pixels ({d} de la colonne)")
                   if part_par == "colonne" else
                   T("{axe_lignes} : {a} · {axe_colonnes} : {b} · {c} pixels ({d} de la ligne)"))
    nl, nc = len(cats_lignes), len(cats_colonnes)
    tot_l = [sum(valeurs[i]) for i in range(nl)]
    tot_c = [sum(valeurs[i][j] for i in range(nl)) for j in range(nc)]
    lignes = []
    for i in range(nl):
        cells = []
        for j in range(nc):
            v = valeurs[i][j]
            ref = tot_c[j] if part_par == "colonne" else tot_l[i]
            part = v / ref if ref else 0
            diag = str(cats_lignes[i]) == str(cats_colonnes[j])
            info = modele_info.format(
                axe_lignes=axe_lignes, a=classes.libelle(cats_lignes[i]), axe_colonnes=axe_colonnes,
                b=classes.libelle(cats_colonnes[j]), c=fmt(v, decimales), d=fmt(part, 1, pourcent=True))
            cells.append({"t": fmt(v, decimales), "v": v, "part": part,
                          "diag": diag, "info": info, "l": i, "c": j})
        fin = [x[1][i] for x in (colonnes_fin or [])]
        lignes.append({"entete": entete_classe(cats_lignes[i], classes), "cellules": cells, "fin": fin})
    pied = [{"libelle": lib, "cellules": cells} for lib, cells in (lignes_fin or [])]
    return {
        "nom": nom, "libelle": libelle, "axe_lignes": axe_lignes, "axe_colonnes": axe_colonnes,
        "entetes": [entete_classe(c, classes) for c in cats_colonnes],
        "entetes_fin": [x[0] for x in (colonnes_fin or [])],
        "lignes": lignes, "pied": pied, "part_par": part_par, "figure": figure or {},
    }
