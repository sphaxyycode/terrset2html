"""Noms et couleurs des classes.

TerrSet ne désigne les classes que par leur numéro dans ERRMAT, CROSSTAB et PCA.
On peut fournir un fichier TOML :

    [classes.1]
    nom = "Eau"
    nom_en = "Water"        # facultatif : nom utilisé dans les pages en anglais
    couleur = "#2166AC"

Sans fichier, les numéros restent affichés et les couleurs suivent la palette
du projet Tallinn, dans l'ordre.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .langues import langue

PALETTE_TALLINN = ["#2166AC", "#E8414A", "#F7B6D2", "#0E4D24",
                   "#E8C547", "#9A8F80", "#7A2E7A"]
PALETTE_SUITE = ["#4E9AC7", "#F28E2B", "#59A14F", "#B07AA1", "#76B7B2",
                 "#FF9DA7", "#EDC948", "#8CD17D", "#D37295", "#79706E"]


@dataclass
class Classes:
    noms: dict[str, str] = field(default_factory=dict)
    couleurs: dict[str, str] = field(default_factory=dict)
    noms_en: dict[str, str] = field(default_factory=dict)
    source: str | None = None

    def nom(self, ident) -> str | None:
        cle = str(ident).strip()
        if langue() == "en" and cle in self.noms_en:
            return self.noms_en[cle]
        return self.noms.get(cle)

    def couleur(self, ident) -> str:
        cle = str(ident).strip()
        if cle in self.couleurs:
            return self.couleurs[cle]
        try:
            n = int(float(cle))
        except ValueError:
            return "#8A979F"
        palette = PALETTE_TALLINN + PALETTE_SUITE
        return palette[(n - 1) % len(palette)] if n >= 1 else "#8A979F"

    def libelle(self, ident) -> str:
        n = self.nom(ident)
        return f"{ident} · {n}" if n else str(ident)


def charger(chemin: str | Path | None) -> Classes:
    if not chemin:
        return Classes()
    chemin = Path(chemin)
    with chemin.open("rb") as f:
        donnees = tomllib.load(f)
    c = Classes(source=chemin.name)
    for ident, info in (donnees.get("classes") or {}).items():
        if isinstance(info, dict):
            if info.get("nom"):
                c.noms[str(ident)] = str(info["nom"])
            if info.get("nom_en"):
                c.noms_en[str(ident)] = str(info["nom_en"])
            if info.get("couleur"):
                c.couleurs[str(ident)] = str(info["couleur"])
        else:
            c.noms[str(ident)] = str(info)
    return c
