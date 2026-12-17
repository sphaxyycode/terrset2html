"""Indicateurs dérivés d'une matrice de confusion (que TerrSet n'affiche pas)."""

from __future__ import annotations


def _div(a: float, b: float) -> float | None:
    return a / b if b else None


def indicateurs_matrice(m: list[list[float]]) -> dict:
    """Matrice carrée, lignes = carte, colonnes = vérité (convention d'ERRMAT).

    Renvoie la précision globale, le Kappa recalculé, et par classe la précision
    producteur (PA), la précision utilisateur (UA) et le F1.
    """
    n = len(m)
    total = sum(sum(l) for l in m)
    diag = [m[i][i] for i in range(n)]
    lignes = [sum(l) for l in m]
    colonnes = [sum(m[i][j] for i in range(n)) for j in range(n)]
    po = _div(sum(diag), total)
    pe = _div(sum(lignes[i] * colonnes[i] for i in range(n)), total * total) if total else None
    kappa = _div(po - pe, 1 - pe) if po is not None and pe is not None and pe != 1 else None
    pa = [_div(diag[i], colonnes[i]) for i in range(n)]
    ua = [_div(diag[i], lignes[i]) for i in range(n)]
    f1 = []
    for p, u in zip(pa, ua):
        f1.append(2 * p * u / (p + u) if p is not None and u is not None and (p + u) > 0 else None)
    f1_valides = [x for x in f1 if x is not None]
    return {
        "total": total,
        "precision_globale": po,
        "kappa": kappa,
        "pa": pa,
        "ua": ua,
        "f1": f1,
        "f1_macro": sum(f1_valides) / len(f1_valides) if f1_valides else None,
        "totaux_lignes": lignes,
        "totaux_colonnes": colonnes,
    }


def transposer(m: list[list]) -> list[list]:
    return [list(x) for x in zip(*m)] if m else []
