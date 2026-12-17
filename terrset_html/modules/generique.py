"""Module non reconnu : titres, paragraphes et tableaux repris tels quels, mais mis en forme."""

from __future__ import annotations

from .. import modele as M
from ..classes import Classes
from ..langues import T
from ..lecture import Document


def analyser(doc: Document, classes: Classes) -> dict:
    r = M.rapport("TERRSET", T("Résultat TerrSet"), doc.titre or doc.chemin.stem)
    r["avertissements"].append(T("Module non reconnu : le contenu est repris sans indicateur supplémentaire."))
    titre_courant, paragraphes = "", []
    n = 0
    for b in doc.blocs:
        if b.genre == "titre":
            if paragraphes:
                r["sections"].append(M.texte(titre_courant, paragraphes))
                paragraphes = []
            titre_courant = b.texte
        elif b.genre == "paragraphe":
            paragraphes.extend(b.texte.split("\n"))
        elif b.genre == "tableau" and not b.tableau.vide:
            if paragraphes:
                r["sections"].append(M.texte(titre_courant, paragraphes))
                paragraphes = []
            n += 1
            entete = any(c.entete for c in b.tableau.lignes[0])
            r["sections"].append(M.tableau_brut(titre_courant or T("Tableau {n}", n=n), b.tableau.textes(), entete=entete))
            titre_courant = ""
    if paragraphes:
        r["sections"].append(M.texte(titre_courant, paragraphes))
    return r
