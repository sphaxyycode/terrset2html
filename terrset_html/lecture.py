"""Lecture tolérante des exports HTML de TerrSet.

Les fichiers écrits par « Save to File » dans la fenêtre « Module Results » sont en
HTML 3.2, encodés en ISO-8859-1, et souvent mal formés :

* MAKESIG répète ``</body></html>`` après chaque ligne et ne ferme pas ``<table>`` ;
* AREA contient des balises fermantes invalides (``</text-align: center>``) ;
* CROSSTAB écrit chaque cellule avec ``<SCRIPT>document.write("<td>…</td>")</SCRIPT>`` ;
* DECISIONFOREST et PCA laissent des tableaux ouverts ou vides.

On nettoie donc le texte avant de le confier à html5lib, qui reconstruit un arbre
comme le ferait un navigateur.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

# ---------------------------------------------------------------- décodage


def decoder(octets: bytes) -> str:
    """UTF-8 si le fichier l'est vraiment, sinon Windows-1252 (sur-ensemble d'ISO-8859-1)."""
    if octets.startswith(b"\xef\xbb\xbf"):
        octets = octets[3:]
    try:
        return octets.decode("utf-8")
    except UnicodeDecodeError:
        return octets.decode("cp1252", errors="replace")


# ---------------------------------------------------------------- nettoyage

_SCRIPT = re.compile(r"<script\b[^>]*>(.*?)</script>", re.I | re.S)
_DOC_WRITE = re.compile(r"""document\.write(?:ln)?\(\s*(["'])((?:\\.|(?!\1).)*)\1\s*\)""", re.S)
_FERMANTE = re.compile(r"</([^>]*)>")
_NOM_BALISE = re.compile(r"^[A-Za-z][A-Za-z0-9]*\s*$")


def _js_chaine(s: str) -> str:
    """Décode les échappements d'une chaîne JavaScript simple (\\x22, \\", \\n…)."""
    s = re.sub(r"\\x([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), s)
    s = re.sub(r"\\u([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), s)
    return (s.replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"')
             .replace("\\'", "'").replace("\\/", "/").replace("\\\\", "\\"))


def deplier_document_write(html: str) -> str:
    """Remplace chaque bloc <script> par le HTML qu'il aurait écrit avec document.write."""

    def remplacer(m: re.Match) -> str:
        morceaux = [_js_chaine(x.group(2)) for x in _DOC_WRITE.finditer(m.group(1))]
        return "".join(morceaux)

    return _SCRIPT.sub(remplacer, html)


def nettoyer(html: str) -> str:
    html = html.replace("\r\n", "\n").replace("\r", "\n")
    html = deplier_document_write(html)
    # balises fermantes invalides (</text-align: center>) et fins de document répétées
    def fermante(m: re.Match) -> str:
        nom = m.group(1).strip()
        if not _NOM_BALISE.match(nom) or nom.lower() in ("body", "html"):
            return ""
        return m.group(0)

    html = _FERMANTE.sub(fermante, html)
    # entités sans point-virgule écrites par CROSSTAB (&nbsp&nbsp)
    html = re.sub(r"&nbsp(?!;)", "&nbsp;", html)
    return html


# ---------------------------------------------------------------- modèle lu


_SAUT = "\u241e"  # marque provisoire des <br /> (pas un espace pour \\s)


def texte(noeud) -> str:
    """Texte d'un nœud, espaces normalisés (insécables compris)."""
    if noeud is None:
        return ""
    t = noeud.get_text(" ") if isinstance(noeud, Tag) else str(noeud)
    return re.sub(r"\s+", " ", t.replace("\xa0", " ")).strip()


@dataclass
class Cellule:
    texte: str
    entete: bool = False


@dataclass
class Tableau:
    lignes: list[list[Cellule]]

    @property
    def vide(self) -> bool:
        return not any(c.texte for ligne in self.lignes for c in ligne)

    def textes(self) -> list[list[str]]:
        return [[c.texte for c in ligne] for ligne in self.lignes]


@dataclass
class Bloc:
    """Un élément de premier niveau du corps, dans l'ordre du document."""
    genre: str          # "titre", "paragraphe" ou "tableau"
    niveau: int = 0     # 2, 3, 4 pour les titres
    texte: str = ""
    tableau: Tableau | None = None


@dataclass
class Document:
    chemin: Path
    titre: str
    blocs: list[Bloc] = field(default_factory=list)
    texte_complet: str = ""

    def tableaux(self, non_vides: bool = True) -> list[Tableau]:
        return [b.tableau for b in self.blocs
                if b.genre == "tableau" and (not non_vides or not b.tableau.vide)]

    def titres(self, niveau: int | None = None) -> list[str]:
        return [b.texte for b in self.blocs
                if b.genre == "titre" and (niveau is None or b.niveau == niveau)]

    def paragraphes(self) -> list[str]:
        return [b.texte for b in self.blocs if b.genre == "paragraphe"]


def _lire_tableau(table: Tag) -> Tableau:
    lignes = []
    for tr in table.find_all("tr"):
        if tr.find_parent("table") is not table:
            continue
        cellules = [Cellule(texte(c).replace(_SAUT, " ").strip(), c.name == "th") for c in tr.find_all(["td", "th"], recursive=False)]
        if cellules:
            lignes.append(cellules)
    return Tableau(lignes)


def _parcourir(noeud: Tag, blocs: list[Bloc]) -> None:
    for enfant in noeud.children:
        if isinstance(enfant, NavigableString):
            t = texte(enfant).replace(_SAUT, " ").strip()
            if type(enfant) is NavigableString and t:
                blocs.append(Bloc("paragraphe", texte=t))
            continue
        if not isinstance(enfant, Tag):
            continue
        nom = enfant.name.lower()
        if nom == "table":
            blocs.append(Bloc("tableau", tableau=_lire_tableau(enfant)))
            # html5lib peut ranger du texte orphelin avant la table ; les tables imbriquées sont rares
        elif nom in ("h1", "h2", "h3", "h4", "h5", "h6"):
            blocs.append(Bloc("titre", niveau=int(nom[1]), texte=texte(enfant)))
        elif nom == "p":
            # un <p> peut contenir des <br /> : on garde une ligne par segment
            segs = [x.strip() for x in texte(enfant).split(_SAUT)]
            t = "\n".join(x for x in segs if x)
            if t:
                blocs.append(Bloc("paragraphe", texte=t))
        elif nom in ("br", "style", "script", "meta", "title", "head"):
            continue
        else:
            _parcourir(enfant, blocs)


def lire(chemin: str | Path) -> Document:
    chemin = Path(chemin)
    brut = decoder(chemin.read_bytes())
    html = nettoyer(brut)
    soupe = BeautifulSoup(html, "html5lib")
    titre = texte(soupe.title) if soupe.title else ""
    for br in soupe.find_all("br"):
        br.replace_with(NavigableString(f" {_SAUT} "))
    blocs: list[Bloc] = []
    if soupe.body:
        _parcourir(soupe.body, blocs)
    complet = texte(soupe.body).replace(_SAUT, " ") if soupe.body else ""
    return Document(chemin=chemin, titre=titre, blocs=blocs, texte_complet=re.sub(r"\s+", " ", complet))


# ---------------------------------------------------------------- type de module

_TYPES = [
    ("errmat", re.compile(r"errmat", re.I)),
    ("decisionforest", re.compile(r"decision\s*forest", re.I)),
    ("makesig", re.compile(r"makesig", re.I)),
    ("area", re.compile(r"^area\b", re.I)),
    ("crosstab", re.compile(r"cross-?tabulation", re.I)),
    ("pca", re.compile(r"\bpca\b|pca_eof", re.I)),
]


def type_de_module(doc: Document) -> str | None:
    """Reconnaît le module TerrSet d'après <title>, puis d'après le premier titre."""
    candidats = [doc.titre] + doc.titres()[:2]
    for cand in candidats:
        for nom, motif in _TYPES:
            if cand and motif.search(cand):
                return nom
    if doc.titre and re.search(r"(results|report)\s*$", doc.titre, re.I) and doc.tableaux():
        return "generique"
    return None


GENERATEUR = "terrset2html"


def est_page_generee(chemin: Path) -> bool:
    """Vrai pour une page déjà produite par terrset2html (à ne pas relire)."""
    try:
        debut = chemin.read_bytes()[:2000]
    except OSError:
        return False
    return f'name="generator" content="{GENERATEUR}'.encode() in debut
