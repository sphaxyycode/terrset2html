"""Ligne de commande : terrset2html <export.html|dossier> -o sortie/"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .classes import Classes, charger
from .figure import PALETTES
from .langues import LANGUE_DEFAUT, LANGUES, T, en_langue, langue
from .lecture import est_page_generee, lire, type_de_module
from .modules import area, crosstab, decisionforest, errmat, generique, makesig, pca
from .rendu import STYLE_DEFAUT, STYLES, ecrire_csv, environnement, page_index, page_rapport

ANALYSEURS = {
    "errmat": errmat.analyser,
    "decisionforest": decisionforest.analyser,
    "makesig": makesig.analyser,
    "area": area.analyser,
    "crosstab": crosstab.analyser,
    "pca": pca.analyser,
    "generique": generique.analyser,
}


def analyser_fichier(chemin: Path, classes: Classes | None = None) -> dict | None:
    """Lit un export et renvoie le rapport (dictionnaire), ou None si ce n'est pas un export TerrSet."""
    doc = lire(chemin)
    module = type_de_module(doc)
    if module is None:
        return None
    classes = classes or Classes()
    r = ANALYSEURS[module](doc, classes)
    r["fichier"] = chemin.name
    r["classes_source"] = classes.source
    r["langue"] = langue()
    return r


def _classes_pour(fichier: Path, racine: Path, imposees: Classes | None) -> Classes:
    if imposees is not None:
        return imposees
    d = fichier.parent
    while True:
        cand = d / "classes.toml"
        if cand.is_file():
            return charger(cand)
        if d == racine or d.parent == d:
            return Classes()
        d = d.parent


def lister(entree: Path, sortie: Path) -> list[Path]:
    if entree.is_file():
        return [entree]
    fichiers = []
    for f in sorted(entree.rglob("*")):
        if f.suffix.lower() not in (".html", ".htm") or not f.is_file():
            continue
        try:
            f.relative_to(sortie)
            continue  # ne pas relire ce qu'on vient d'écrire
        except ValueError:
            pass
        fichiers.append(f)
    return fichiers


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="terrset2html",
        description="Met en forme les exports HTML de TerrSet (ERRMAT, DECISIONFOREST, MAKESIG, AREA, "
                    "CROSSTAB, PCA) en pages HTML autonomes, dans le style du projet Tallinn.")
    p.add_argument("entree", type=Path, nargs="?",
                   help="un export HTML de TerrSet ou un dossier (parcouru récursivement) ; "
                        "sans argument, l'application s'ouvre dans le navigateur")
    p.add_argument("-o", "--sortie", type=Path, default=Path("sortie_html"), help="dossier de sortie (défaut : sortie_html)")
    p.add_argument("-c", "--classes", type=Path, help="fichier TOML des noms et couleurs des classes "
                   "(sinon, un classes.toml placé à côté des exports est utilisé s'il existe)")
    p.add_argument("--csv", action="store_true", help="écrire aussi un CSV par tableau")
    p.add_argument("--palette", choices=sorted(PALETTES), default=None,
                   help="couleurs des matrices (défaut : rouge pour ERRMAT, vert pour CROSSTAB)")
    p.add_argument("--style", choices=sorted(STYLES), default=STYLE_DEFAUT,
                   help=f"style des pages : latex (police Latin Modern, article LaTeX) ou tallinn "
                        f"(charte du projet Tallinn) ; défaut : {STYLE_DEFAUT}")
    p.add_argument("--langue", "--lang", choices=sorted(LANGUES), default=LANGUE_DEFAUT,
                   help="langue des pages : fr ou en (défaut : fr)")
    p.add_argument("--titre", default=None, help="titre de la page d'index")
    p.add_argument("-q", "--silencieux", action="store_true", help="n'afficher que les erreurs")
    p.add_argument("--version", action="version", version=f"terrset2html {__version__}")
    a = p.parse_args(argv)
    if a.entree is None:  # pas de fichier : application de dépôt dans le navigateur
        from .app import main as app
        return app(["--langue", a.langue])
    with en_langue(a.langue):
        return _produire(a, p)


def _produire(a: argparse.Namespace, p: argparse.ArgumentParser) -> int:
    entree = a.entree.resolve()
    if not entree.exists():
        p.error(f"introuvable : {a.entree}")
    sortie = a.sortie.resolve()
    sortie.mkdir(parents=True, exist_ok=True)
    racine = entree if entree.is_dir() else entree.parent
    imposees = charger(a.classes) if a.classes else None
    env = environnement(a.palette, a.style)

    produits, ignores, erreurs = [], [], 0
    for f in lister(entree, sortie):
        rel = f.relative_to(racine)
        if est_page_generee(f):
            ignores.append((str(rel), T("page déjà produite par terrset2html")))
            continue
        try:
            r = analyser_fichier(f, _classes_pour(f, racine, imposees))
        except Exception as e:  # un export illisible ne doit pas arrêter tout le dossier
            erreurs += 1
            ignores.append((str(rel), T("erreur de lecture : {e}", e=e)))
            print(f"ERREUR  {rel} : {e}", file=sys.stderr)
            continue
        if r is None:
            ignores.append((str(rel), T("pas un export TerrSet reconnu")))
            if not a.silencieux:
                print(f"ignoré  {rel}")
            continue
        cible = sortie / rel.parent / (f.stem + ".html")
        cible.parent.mkdir(parents=True, exist_ok=True)
        lien_index = os.path.relpath(sortie / "index.html", cible.parent) if entree.is_dir() else None
        cible.write_text(page_rapport(r, lien_index, env), encoding="utf-8")
        if a.csv:
            ecrire_csv(r, cible.parent, f.stem)
        produits.append({"r": r, "lien": os.path.relpath(cible, sortie),
                         "dossier": str(rel.parent) if str(rel.parent) != "." else ""})
        if not a.silencieux:
            print(f"{r['module']:<15} {rel}  →  {cible.relative_to(sortie)}")

    if entree.is_dir():
        titre = a.titre or T("Rapports TerrSet : {nom}", nom=entree.name)
        (sortie / "index.html").write_text(page_index(titre, produits, ignores, env), encoding="utf-8")
    if not a.silencieux:
        print(f"{len(produits)} page(s) dans {sortie}" + (f", {len(ignores)} fichier(s) ignoré(s)" if ignores else ""))
    return 1 if erreurs and not produits else 0
