"""Affichage des rapports avec Jinja2 (pages HTML autonomes)."""

from __future__ import annotations

import base64
import csv
from functools import lru_cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from . import __version__
from .figure import LATEX, PALETTES, TALLINN, figure_matrice
from .langues import T, TM, date_du_jour, en_langue, langue
from .lecture import GENERATEUR

_ICI = Path(__file__).parent

# style : (feuille de style, thème des figures, polices intégrées)
STYLES = {
    "latex": ("latex.css", LATEX, "T2H LM"),
    "tallinn": ("charte_tallinn.css", TALLINN, "T2H Sans"),
}
STYLE_DEFAUT = "latex"

_POLICES = [  # (fichier, famille, graisse, style)
    ("t2h-lmroman10-regular.woff2", "T2H LM Roman", "normal", "normal"),
    ("t2h-lmroman10-bold.woff2", "T2H LM Roman", "bold", "normal"),
    ("t2h-lmroman10-italic.woff2", "T2H LM Roman", "normal", "italic"),
    ("t2h-lmromancaps10-regular.woff2", "T2H LM Roman Caps", "normal", "normal"),
    ("t2h-lmmono10-regular.woff2", "T2H LM Mono", "normal", "normal"),
    ("t2h-sans-regular.woff2", "T2H Sans", "normal", "normal"),
    ("t2h-sans-bold.woff2", "T2H Sans", "bold", "normal"),
    ("t2h-sans-italic.woff2", "T2H Sans", "normal", "italic"),
]


@lru_cache(maxsize=4)
def css_polices(prefixe: str = "T2H") -> str:
    """@font-face des polices dont le nom commence par prefixe, en base64 (pages autonomes, hors ligne)."""
    regles = []
    for fichier, famille, graisse, style in _POLICES:
        if not famille.startswith(prefixe):
            continue
        donnees = base64.b64encode((_ICI / "statique" / "polices" / fichier).read_bytes()).decode()
        regles.append(f"@font-face {{ font-family: '{famille}'; font-weight: {graisse}; font-style: {style}; "
                      f"font-display: block; src: url(data:font/woff2;base64,{donnees}) format('woff2'); }}")
    return "\n".join(regles)


def environnement(palette: str | None = None, style: str = STYLE_DEFAUT) -> Environment:
    """palette : impose l'échelle de couleur des matrices (sinon celle choisie par chaque module) ;
    style : « latex » (Latin Modern, article LaTeX) ou « tallinn » (charte du projet Tallinn)."""
    if palette is not None and palette not in PALETTES:
        raise ValueError(f"palette inconnue : {palette} (choix : {', '.join(PALETTES)})")
    if style not in STYLES:
        raise ValueError(f"style inconnu : {style} (choix : {', '.join(STYLES)})")
    feuille, theme, familles = STYLES[style]
    env = Environment(
        loader=FileSystemLoader([_ICI / "gabarits", _ICI / "statique"]),
        autoescape=select_autoescape(["html"], default_for_string=True, default=True),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["brut"] = lambda v: "" if v is None else (int(v) if isinstance(v, float) and v.is_integer() else v)
    env.filters["radical"] = lambda nom: Path(nom or "rapport").stem
    env.globals.update(generateur=GENERATEUR, version=__version__,
                       T=T, TM=TM, date=date_du_jour, langue=langue,
                       deux_points=lambda: ": " if langue() == "en" else " : ",
                       style=style, feuille=feuille, polices_css=Markup(css_polices(familles)),
                       figure_matrice=lambda vue, s: figure_matrice(vue, palette or s.get("palette", "rouge"), theme))
    return env


def page_rapport(r: dict, lien_index: str | None = None, env: Environment | None = None,
                 app: dict | None = None) -> str:
    """app : barre de l'application (lien d'enregistrement), absente des pages enregistrées."""
    env = env or environnement()
    with en_langue(r.get("langue") or langue()):  # celle de l'analyse
        return env.get_template("rapport.html").render(r=r, lien_index=lien_index, app=app)


def page_index(titre: str, rapports: list[dict], ignores: list[tuple[str, str]],
               env: Environment | None = None, app: dict | None = None) -> str:
    env = env or environnement()
    return env.get_template("index.html").render(titre=titre, rapports=rapports, ignores=ignores, app=app)


def _brut(c: dict) -> str:
    v = c.get("v")
    if isinstance(v, float):
        return repr(round(v, 10))
    return "" if v is None else str(v)


def ecrire_csv(r: dict, dossier: Path, prefixe: str) -> list[Path]:
    """Un CSV par tableau ou matrice (séparateur virgule, point décimal)."""
    ecrits = []
    for k, s in enumerate(r["sections"], start=1):
        if s["type"] == "tableau":
            lignes = [[c["libelle"] for c in s["colonnes"]]]
            lignes += [[_brut(c) for c in l] for l in s["lignes"]]
            lignes += [[_brut(c) for c in l] for l in s["pied"]]
        elif s["type"] == "matrice":
            v = s["vues"][0]
            lignes = [[f'{v["axe_lignes"]} \\ {v["axe_colonnes"]}'] + [e["t"] for e in v["entetes"]] + v["entetes_fin"]]
            for l in v["lignes"]:
                lignes.append([l["entete"]["t"]] + [_brut(c) for c in l["cellules"]] + [_brut(c) for c in l["fin"]])
            for p in v["pied"]:
                lignes.append([p["libelle"]] + [_brut(c) for c in p["cellules"]])
        else:
            continue
        chemin = dossier / f"{prefixe}_{k:02d}_{s['id']}.csv"
        with chemin.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(lignes)
        ecrits.append(chemin)
    return ecrits
