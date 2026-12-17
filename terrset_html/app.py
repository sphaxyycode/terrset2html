"""Application locale : déposer un export HTML de TerrSet, obtenir la page mise en forme.

    terrset2html-app              # ouvre http://127.0.0.1:8460 dans le navigateur

Serveur de la bibliothèque standard (aucune dépendance de plus). Les exports
déposés sont lus dans un dossier temporaire puis effacés ; les pages produites
restent en mémoire le temps de la session.
"""

from __future__ import annotations

import argparse
import email.parser
import email.policy
import io
import re
import secrets
import tempfile
import threading
import webbrowser
import zipfile
from collections import OrderedDict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from markupsafe import Markup

from . import __version__
from .classes import Classes, charger
from .cli import analyser_fichier
from .figure import PALETTES
from .langues import LANGUE_DEFAUT, LANGUES, T, en_langue, langue
from .rendu import STYLE_DEFAUT, STYLES, css_polices, environnement, page_index, page_rapport

PORT_DEFAUT = 8460
TAILLE_MAX = 25 * 1024 * 1024   # 25 Mo par envoi
GARDER = 60                     # pages gardées en mémoire


class Memoire:
    """Pages produites pendant la session (les plus anciennes sont oubliées)."""

    def __init__(self, garder: int = GARDER):
        self.garder = garder
        self.rapports: OrderedDict[str, dict] = OrderedDict()
        self.lots: OrderedDict[str, dict] = OrderedDict()
        self.verrou = threading.Lock()

    def _ranger(self, od: OrderedDict, cle: str, valeur: dict) -> str:
        with self.verrou:
            od[cle] = valeur
            while len(od) > self.garder:
                od.popitem(last=False)
        return cle

    def ajouter_rapport(self, r: dict[str, dict], options: dict) -> str:
        """r : le même rapport dans chaque langue, {"fr": …, "en": …}."""
        return self._ranger(self.rapports, secrets.token_urlsafe(8), {"r": r, "options": options})

    def ajouter_lot(self, ids: list[str], ignores: list, options: dict) -> str:
        return self._ranger(self.lots, secrets.token_urlsafe(8), {"ids": ids, "ignores": ignores, "options": options})


def lire_formulaire(type_contenu: str, corps: bytes) -> tuple[dict[str, str], list[tuple[str, str, bytes]]]:
    """Formulaire multipart : (champs texte, [(champ, nom de fichier, octets)])."""
    entete = f"Content-Type: {type_contenu}\r\nMIME-Version: 1.0\r\n\r\n".encode()
    msg = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(entete + corps)
    champs, fichiers = {}, []
    if not msg.is_multipart():
        return champs, fichiers
    for part in msg.iter_parts():
        nom = part.get_param("name", header="content-disposition")
        if not nom:
            continue
        fichier = part.get_filename()
        octets = part.get_payload(decode=True) or b""
        if fichier is not None:
            if octets:
                fichiers.append((nom, Path(fichier).name, octets))
        else:
            champs[nom] = octets.decode("utf-8", "replace")
    return champs, fichiers


def _nom_sur(nom: str) -> str:
    nom = re.sub(r"[^\w.\-]+", "_", nom).strip("._") or "export"
    return nom if nom.lower().endswith((".html", ".htm")) else nom + ".html"


def _dans_chaque_langue(fonction) -> dict:
    resultat = {}
    for code in LANGUES:
        with en_langue(code):
            resultat[code] = fonction()
    return resultat


def convertir(fichiers: list[tuple[str, bytes]], classes_toml: bytes | None) -> tuple[list[dict], list[tuple]]:
    """Analyse des exports déposés : (rapports, [(fichier, raison)] pour ceux qui n'ont pas pu l'être).

    Chaque rapport est préparé en français et en anglais, {"fr": …, "en": …} : l'export n'étant pas
    conservé, c'est ce qui permet de changer de langue ensuite. Les raisons aussi.
    """
    rapports, ignores = [], []
    with tempfile.TemporaryDirectory(prefix="terrset2html-") as d:
        d = Path(d)
        classes = Classes()
        if classes_toml:
            (d / "classes.toml").write_bytes(classes_toml)
            classes = charger(d / "classes.toml")
        for nom, octets in fichiers:
            chemin = d / _nom_sur(nom)
            chemin.write_bytes(octets)
            try:
                versions = _dans_chaque_langue(lambda: analyser_fichier(chemin, classes))  # noqa: B023
            except Exception as e:  # un export illisible ne doit pas arrêter le lot
                ignores.append((nom, _dans_chaque_langue(lambda: T("lecture impossible ({e})", e=e))))  # noqa: B023
                continue
            if versions[LANGUE_DEFAUT] is None:
                ignores.append((nom, _dans_chaque_langue(lambda: T("ce n'est pas un export TerrSet reconnu"))))
                continue
            for r in versions.values():
                r["fichier"] = nom
            rapports.append(versions)
    return rapports, ignores


class Gestionnaire(BaseHTTPRequestHandler):
    server_version = f"terrset2html/{__version__}"
    memoire: Memoire
    langue_defaut = LANGUE_DEFAUT
    _choix = ""   # langue demandée dans l'adresse, à retenir dans le cookie

    # ------------------------------------------------------------ outils
    def _envoyer(self, statut: int, corps: bytes, type_: str = "text/html; charset=utf-8",
                 entetes: dict | None = None) -> None:
        self.send_response(statut)
        self.send_header("Content-Type", type_)
        self.send_header("Content-Length", str(len(corps)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if self._choix:
            self.send_header("Set-Cookie", f"langue={self._choix}; Path=/; Max-Age=31536000; SameSite=Lax")
        for k, v in (entetes or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corps)

    def _html(self, texte: str, statut: int = 200, entetes: dict | None = None) -> None:
        self._envoyer(statut, texte.encode("utf-8"), entetes=entetes)

    def _langue(self) -> str:
        """Langue demandée : ?langue=…, sinon celle du dernier choix (cookie), sinon celle par défaut."""
        voulue = parse_qs(urlsplit(self.path).query).get("langue", [""])[0]
        self._choix = voulue if voulue in LANGUES else ""
        if self._choix:
            return self._choix
        m = re.search(r"(?:^|;\s*)langue=(\w+)", self.headers.get("Cookie") or "")
        return m.group(1) if m and m.group(1) in LANGUES else self.langue_defaut

    @staticmethod
    def _lien(chemin: str) -> str:
        """Lien interne qui garde la langue, même sans cookie."""
        return f"{chemin}?langue={langue()}"

    def _barre(self, **champs) -> dict:
        return {"langues": LANGUES, "racine": self._lien("/"), **champs}

    @staticmethod
    def _raisons(ignores: list[tuple]) -> list[tuple[str, str]]:
        return [(nom, raison[langue()] if isinstance(raison, dict) else raison) for nom, raison in ignores]

    def _rediriger(self, chemin: str) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", self._lien(chemin))
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _accueil(self, erreurs: list[tuple[str, str]] | None = None, statut: int = 200, options: dict | None = None):
        env = environnement(style=(options or {}).get("style", STYLE_DEFAUT))
        recents = [{"lien": self._lien(f"/rapport/{k}"), "r": v["r"][langue()]} for k, v in reversed(self.memoire.rapports.items())][:12]
        self._html(env.get_template("accueil.html").render(
            erreurs=self._raisons(erreurs or []), recents=recents, palettes=PALETTES, styles=list(STYLES),
            options=options or {"style": STYLE_DEFAUT, "palette": ""}, taille_max=TAILLE_MAX // (1024 * 1024),
            polices_css=Markup(css_polices()),  # toutes : la page montre un aperçu de chaque style
            app=self._barre(accueil=True)),
            statut)

    def _page(self, ident: str, telecharger: bool = False) -> None:
        x = self.memoire.rapports.get(ident)
        if not x:
            return self._introuvable()
        o = x["options"]
        env = environnement(o.get("palette") or None, o.get("style", STYLE_DEFAUT))
        r = x["r"][langue()]
        nom = Path(r["fichier"]).stem + ("_terrset2html_en.html" if langue() == "en" else "_terrset2html.html")
        if telecharger:
            html = page_rapport(r, None, env)
            return self._html(html, entetes={
                "Content-Disposition": f"attachment; filename*=UTF-8''{quote(nom)}"})
        app = self._barre(telecharger=self._lien(f"/rapport/{ident}/telecharger"), nom=nom)
        self._html(page_rapport(r, None, env, app=app))

    def _introuvable(self) -> None:
        titre, retour = T("Introuvable"), T("Retour à l'accueil")
        message = T("Page introuvable (l'application a peut-être été relancée).")
        self._html(f"<!DOCTYPE html><html lang={langue()}><meta charset=utf-8><title>{titre}</title>"
                   f"<p>{message} <a href='{self._lien('/')}'>{retour}</a></p>", 404)

    def log_message(self, format, *args):  # noqa: A002 - signature imposée
        pass  # pas de journal des requêtes dans le terminal

    # ------------------------------------------------------------ routes
    def do_HEAD(self):  # noqa: N802
        self.do_GET()

    def do_GET(self):  # noqa: N802
        with en_langue(self._langue()):
            self._get()

    def do_POST(self):  # noqa: N802
        with en_langue(self._langue()):
            self._post()

    def _get(self) -> None:
        chemin = urlsplit(self.path).path
        if chemin in ("/", "/index.html"):
            return self._accueil()
        m = re.fullmatch(r"/rapport/([\w-]+)(/telecharger)?", chemin)
        if m:
            return self._page(m.group(1), bool(m.group(2)))
        m = re.fullmatch(r"/lot/([\w-]+)(/zip)?", chemin)
        if m:
            return self._lot(m.group(1), bool(m.group(2)))
        if chemin == "/favicon.ico":
            return self._envoyer(204, b"", "image/x-icon")
        self._introuvable()

    def _post(self) -> None:
        if urlsplit(self.path).path != "/convertir":
            return self._introuvable()
        longueur = int(self.headers.get("Content-Length") or 0)
        if longueur > TAILLE_MAX:
            self.rfile.read(min(longueur, TAILLE_MAX * 2))
            return self._accueil([("", T("envoi trop gros (plus de {n} Mo)", n=TAILLE_MAX // (1024 * 1024)))], 413)
        champs, fichiers = lire_formulaire(self.headers.get("Content-Type", ""), self.rfile.read(longueur))
        with en_langue(champs.get("langue") if champs.get("langue") in LANGUES else langue()):
            self._convertir(champs, fichiers)

    def _convertir(self, champs: dict[str, str], fichiers: list[tuple[str, str, bytes]]) -> None:
        options = {"style": champs.get("style") if champs.get("style") in STYLES else STYLE_DEFAUT,
                   "palette": champs.get("palette") if champs.get("palette") in PALETTES else ""}
        exports = [(n, o) for champ, n, o in fichiers if champ == "exports"]
        toml = next((o for champ, n, o in fichiers if champ == "classes"), None)
        if not exports:
            return self._accueil([("", T("aucun fichier reçu : choisissez un export HTML de TerrSet"))], 400, options)
        try:
            rapports, ignores = convertir(exports, toml)
        except Exception as e:  # classes.toml mal écrit, par exemple
            return self._accueil([("classes.toml", T("illisible ({e})", e=e))], 400, options)
        if not rapports:
            return self._accueil(ignores, 422, options)
        ids = [self.memoire.ajouter_rapport(r, options) for r in rapports]
        if len(ids) == 1 and not ignores:
            return self._rediriger(f"/rapport/{ids[0]}")
        lot = self.memoire.ajouter_lot(ids, ignores, options)
        self._rediriger(f"/lot/{lot}")

    def _lot(self, ident: str, zip_: bool) -> None:
        lot = self.memoire.lots.get(ident)
        if not lot:
            return self._introuvable()
        o = lot["options"]
        env = environnement(o.get("palette") or None, o.get("style", STYLE_DEFAUT))
        presents = [(i, self.memoire.rapports[i]["r"][langue()]) for i in lot["ids"] if i in self.memoire.rapports]
        ignores = self._raisons(lot["ignores"])
        if zip_:
            tampon = io.BytesIO()
            noms = {}
            with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
                produits = []
                for i, r in presents:
                    nom = Path(r["fichier"]).stem + ".html"
                    while nom in noms:  # deux exports du même nom
                        nom = Path(nom).stem + "_bis.html"
                    noms[nom] = True
                    z.writestr(nom, page_rapport(r, "index.html", env))
                    produits.append({"r": r, "lien": nom, "dossier": ""})
                z.writestr("index.html", page_index(T("Rapports TerrSet"), produits, ignores, env))
            return self._envoyer(200, tampon.getvalue(), "application/zip", {
                "Content-Disposition": "attachment; filename=rapports_terrset2html.zip"})
        produits = [{"r": r, "lien": self._lien(f"/rapport/{i}"), "dossier": ""} for i, r in presents]
        app = self._barre(telecharger=self._lien(f"/lot/{ident}/zip"), nom="rapports_terrset2html.zip", zip=True)
        self._html(page_index(T("Exports mis en forme"), produits, ignores, env, app=app))


def servir(hote: str = "127.0.0.1", port: int = PORT_DEFAUT, ouvrir: bool = True,
           langue_defaut: str = LANGUE_DEFAUT) -> None:
    Gestionnaire.langue_defaut = langue_defaut
    Gestionnaire.memoire = Memoire()
    serveur = ThreadingHTTPServer((hote, port), Gestionnaire)
    url = f"http://{'127.0.0.1' if hote in ('', '0.0.0.0') else hote}:{port}/"
    print(f"terrset2html {__version__} : application ouverte sur {url}  (Ctrl+C pour arrêter)")
    if ouvrir:
        threading.Timer(0.6, webbrowser.open, (url,)).start()
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt.")
    finally:
        serveur.server_close()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="terrset2html-app",
                                description="Application locale : déposez un export HTML de TerrSet, "
                                            "récupérez la page mise en forme.")
    p.add_argument("--port", type=int, default=PORT_DEFAUT, help=f"port (défaut : {PORT_DEFAUT})")
    p.add_argument("--hote", default="127.0.0.1",
                   help="adresse d'écoute (défaut : 127.0.0.1, cet ordinateur seulement)")
    p.add_argument("--langue", "--lang", choices=sorted(LANGUES), default=LANGUE_DEFAUT,
                   help="langue de départ, fr ou en (défaut : fr) ; elle se change ensuite dans la page")
    p.add_argument("--sans-navigateur", action="store_true", help="ne pas ouvrir le navigateur")
    p.add_argument("--version", action="version", version=f"terrset2html {__version__}")
    a = p.parse_args(argv)
    servir(a.hote, a.port, not a.sans_navigateur, a.langue)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
