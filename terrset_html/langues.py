"""Langue des pages : français (défaut) ou anglais.

Les textes sont écrits en français dans le code et passent par T("…") ;
EN donne leur traduction. La langue active vaut pour le fil d'exécution en
cours (une requête de l'application, ou un appel de la ligne de commande).
"""

from __future__ import annotations

import datetime as dt
from contextlib import contextmanager
from contextvars import ContextVar

from markupsafe import Markup

LANGUES = {"fr": "Français", "en": "English"}
LANGUE_DEFAUT = "fr"
_active: ContextVar[str] = ContextVar("langue", default=LANGUE_DEFAUT)


def langue() -> str:
    return _active.get()


@contextmanager
def en_langue(code: str):
    """with en_langue("en"): … (revient ensuite à la langue précédente)."""
    if code not in LANGUES:
        raise ValueError(f"langue inconnue : {code} (choix : {', '.join(LANGUES)})")
    jeton = _active.set(code)
    try:
        yield
    finally:
        _active.reset(jeton)


def T(texte: str, **valeurs) -> str:  # noqa: N802 - nom court, présent partout
    """Texte dans la langue active ; {nom} est remplacé par la valeur donnée."""
    if langue() == "en":
        texte = EN.get(texte, texte)
    return texte.format(**valeurs) if valeurs else texte


def TM(texte: str, **valeurs) -> Markup:  # noqa: N802
    """Comme T, pour un texte contenant du HTML (les valeurs sont échappées)."""
    texte = Markup(T(texte))
    return texte.format(**valeurs) if valeurs else texte


_MOIS_EN = ("January February March April May June July August September October November December").split()


def date_du_jour() -> str:
    d = dt.date.today()
    return f"{d.day} {_MOIS_EN[d.month - 1]} {d.year}" if langue() == "en" else d.strftime("%d/%m/%Y")


EN = {
    # ---- communs
    "calculé": "calculated",
    "calculée": "calculated",
    "Classe": "Class",
    "Classes": "Classes",
    "classes": "classes",
    "{a} classes": "{a} classes",
    "Pixels": "Pixels",
    "Nom": "Name",
    "Tableau {a}": "Table {a}",
    "Tableau {n}": "Table {n}",
    "Colonne {a}": "Column {a}",
    "(tableau vide)": "(empty table)",
    "oui": "yes",
    "non": "no",
    "{axe_lignes} : {a} · {axe_colonnes} : {b} · {c} pixels ({d} de la colonne)":
        "{axe_lignes}: {a} · {axe_colonnes}: {b} · {c} pixels ({d} of the column)",
    "{axe_lignes} : {a} · {axe_colonnes} : {b} · {c} pixels ({d} de la ligne)":
        "{axe_lignes}: {a} · {axe_colonnes}: {b} · {c} pixels ({d} of the row)",
    # ---- ERRMAT
    "vérité": "truth",
    "carte": "map",
    "Matrice de confusion (ERRMAT)": "Confusion matrix (ERRMAT)",
    "Matrice de confusion : {carte} contre {verite}": "Confusion matrix: {carte} against {verite}",
    "Carte classée : {carte} · vérité terrain : {verite}": "Classified map: {carte} · ground truth: {verite}",
    "La précision globale recalculée depuis la matrice diffère de celle de TerrSet.":
        "The overall accuracy recomputed from the matrix differs from the one given by TerrSet.",
    "Précision globale": "Overall accuracy",
    "IC à 95 % : {a} – {b}": "95% CI: {a} – {b}",
    "TerrSet (1 − erreur globale)": "TerrSet (1 − overall error)",
    "Kappa global": "Overall Kappa",
    "accord au-delà du hasard": "agreement beyond chance",
    "F1 macro": "Macro F1",
    "moyenne des F1 par classe": "mean of the per-class F1",
    "Pixels de validation": "Validation pixels",
    "Matrice de confusion – {carte} vs vérité terrain ({verite})": "Confusion matrix – {carte} vs ground truth ({verite})",
    "Précision globale = {a}": "Overall accuracy = {a}",
    "Classe réelle (vérité terrain)": "Actual class (ground truth)",
    "Classe prédite ({carte})": "Predicted class ({carte})",
    "Lignes = vérité terrain, part de chaque classe réelle": "Rows = ground truth, share of each actual class",
    "Lignes = carte (comme TerrSet), part de chaque classe réelle": "Rows = map (as in TerrSet), share of each actual class",
    "Vérité ({verite})": "Truth ({verite})",
    "Carte ({carte})": "Map ({carte})",
    "Erreur d'omission": "Omission error",
    "Erreur de commission": "Commission error",
    "% de la classe réelle": "% of the actual class",
    "Matrice de confusion": "Confusion matrix",
    "Chaque cellule donne l'effectif et sa part de la classe réelle ; la diagonale correspond aux pixels bien classés. "
    "Survolez une cellule pour le détail. Le tableau détaillé ajoute les totaux et les erreurs d'omission et de "
    "commission de TerrSet.":
        "Each cell gives the count and its share of the actual class; the diagonal holds the correctly classified "
        "pixels. Hover over a cell for details. The detailed table adds the totals and TerrSet's omission and "
        "commission errors.",
    "Pixels de vérité": "Truth pixels",
    "Précision producteur": "Producer's accuracy",
    "Précision utilisateur": "User's accuracy",
    "KIA ({role} en référence)": "KIA ({role} as reference)",
    "Ensemble": "Overall",
    "PG {a}": "OA {a}",
    "macro {a}": "macro {a}",
    "Kappa {a}": "Kappa {a}",
    "Précisions par classe": "Per-class accuracy",
    "Précision producteur = 1 − erreur d'omission ; précision utilisateur = 1 − erreur de commission (valeurs de "
    "TerrSet). F1 = moyenne harmonique des deux, calculée par terrset2html. Le KIA par classe est celui de l'export.":
        "Producer's accuracy = 1 − omission error; user's accuracy = 1 − commission error (TerrSet values). "
        "F1 = harmonic mean of the two, calculated by terrset2html. The per-class KIA comes from the export.",
    "Intervalles de confiance de l'erreur globale": "Confidence intervals of the overall error",
    "Niveau": "Level",
    "± (proportion)": "± (proportion)",
    "Erreur min.": "Min. error",
    "Erreur max.": "Max. error",
    "Précision globale correspondante": "Corresponding overall accuracy",
    # ---- CROSSTAB
    "image 1": "image 1",
    "image 2": "image 2",
    "Tableau croisé (CROSSTAB)": "Cross-tabulation (CROSSTAB)",
    "Tableau croisé : {img_c} et {img_l}": "Cross-tabulation: {img_c} and {img_l}",
    "1re image : {img_c} (colonnes de TerrSet) · 2e image : {img_l} (lignes)":
        "1st image: {img_c} (TerrSet columns) · 2nd image: {img_l} (rows)",
    " · créé le {a}": " · created {a}",
    "Pixels comparés": "Pixels compared",
    "{a} × {b} catégories": "{a} × {b} categories",
    "Même catégorie dans les deux images": "Same category in both images",
    "diagonale du tableau (pertinent si les légendes sont identiques)":
        "diagonal of the table (relevant if both legends are the same)",
    "accord entre les deux images": "agreement between the two images",
    "V de Cramér": "Cramér's V",
    "χ² = {a}, ddl = {b}, p = {c}": "χ² = {a}, df = {b}, p = {c}",
    "Tableau croisé – {img_c} vs {img_l}": "Cross-tabulation – {img_c} vs {img_l}",
    "Même catégorie = {a}": "Same category = {a}",
    "Kappa = {a}": "Kappa = {a}",
    "Catégorie dans {img_c}": "Category in {img_c}",
    "Catégorie dans {img_l}": "Category in {img_l}",
    "% de la catégorie de {img_c}": "% of the {img_c} category",
    "Lignes = {img_c} (de → vers), part de chaque catégorie de départ":
        "Rows = {img_c} (from → to), share of each starting category",
    "Lignes = {img_l} (comme TerrSet), part de chaque catégorie de {img_c}":
        "Rows = {img_l} (as in TerrSet), share of each {img_c} category",
    "Tableau croisé des pixels": "Pixel cross-tabulation",
    "Chaque cellule donne le nombre de pixels et sa part de la catégorie de départ ({img_c}). "
    "Survolez une cellule pour le détail.":
        "Each cell gives the number of pixels and its share of the starting category ({img_c}). "
        "Hover over a cell for details.",
    "Changements de catégorie (hors diagonale)": "Category changes (off the diagonal)",
    "De ({img_c})": "From ({img_c})",
    "Vers ({img_l})": "To ({img_l})",
    "Part de l'image": "Share of the image",
    "Part de la catégorie de départ": "Share of the starting category",
    "Triez les colonnes pour retrouver les principaux échanges entre catégories.":
        "Sort the columns to find the main exchanges between categories.",
    "Tableau croisé en proportions (TerrSet)": "Proportional cross-tabulation (TerrSet)",
    # ---- DECISIONFOREST
    "Forêt aléatoire (DECISIONFOREST)": "Random forest (DECISIONFOREST)",
    "Forêt aléatoire : modèle et performance": "Random forest: model and performance",
    "Variables explicatives": "Independent variables",
    "Variable explicative {a}": "Independent variable {a}",
    "Variable": "Variable",
    "N°": "No.",
    "Précision hors sac (OOB)": "Out-of-bag (OOB) accuracy",
    "évaluée sur les pixels laissés de côté par chaque arbre": "measured on the pixels each tree left out",
    "OOB skill": "OOB skill",
    "précision corrigée du hasard": "accuracy corrected for chance",
    "Arbres": "Trees",
    "{a} variables par nœud": "{a} variables per split",
    "Fichier d'entraînement : {entr}": "Training site file: {entr}",
    "Fichier d'entraînement": "Training site file",
    "Nombre d'arbres": "Number of trees",
    "Variables tirées à chaque nœud": "Variables drawn at each split",
    "Score hors sac (OOB skill)": "Out-of-bag (OOB) skill",
    "Fichiers d'entrée": "Input files",
    "Paramètres et performance": "Parameters and performance",
    # ---- MAKESIG
    "Signatures spectrales (MAKESIG)": "Spectral signatures (MAKESIG)",
    "Signatures : échantillons d'entraînement": "Signatures: training samples",
    "{a} lignes répétées dans l'export (rapports successifs ajoutés au même fichier) ont été retirées.":
        "{a} repeated rows in the export (successive reports appended to the same file) were removed.",
    "Échantillons par classe": "Samples per class",
    "Pixels d'entraînement": "Training pixels",
    "Taille minimale requise": "Minimum size required",
    "Minimum atteint": "Minimum reached",
    "toutes classes": "all classes",
    "Plus petit échantillon": "Smallest sample",
    "classe {a} ({b})": "class {a} ({b})",
    "Taille minimale atteinte": "Minimum size reached",
    # ---- AREA
    "Surfaces par catégorie (AREA)": "Area by category (AREA)",
    "Surfaces par catégorie : {fichier}": "Area by category: {fichier}",
    "Surfaces par catégorie": "Area by category",
    "Surface de chaque catégorie": "Area of each category",
    "Catégorie": "Category",
    "Catégories": "Categories",
    "Légende": "Legend",
    "Surface ({unite})": "Area ({unite})",
    "Part": "Share",
    "{a} catégories": "{a} categories",
    "Dans l'export, la colonne Légende n'est remplie que pour certaines catégories.":
        "In the export, the Legend column is only filled in for some categories.",
    "Surface totale": "Total area",
    "{a} km²": "{a} km²",
    "Catégorie la plus étendue": "Largest category",
    "{a} de la surface": "{a} of the area",
    "Image classée : {fichier} · unité : {a}": "Classified image: {fichier} · unit: {a}",
    "cellules": "cells",
    "pi²": "ft²",
    # ---- PCA
    "Analyse en composantes principales (PCA)": "Principal component analysis (PCA)",
    "Analyse en composantes principales": "Principal component analysis",
    "Analyse en composantes principales, {lisible}": "Principal component analysis, {lisible}",
    "mode T": "T-mode",
    "mode S": "S-mode",
    "Variance expliquée par composante": "Variance explained by each component",
    "Composante": "Component",
    "% de variance": "% variance",
    "% cumulé": "Cumulative %",
    "Valeur propre": "Eigenvalue",
    "Le % cumulé est calculé par terrset2html.": "The cumulative % is calculated by terrset2html.",
    "Variance de C1": "C1 variance",
    "première composante": "first component",
    "variance cumulée": "cumulative variance",
    "Composantes": "Components",
    "dans l'export": "in the export",
    "Chargement": "Loading",
    "Chargements des composantes": "Component loadings",
    "Corrélation de chaque image (ligne de l'export) avec chaque composante. En mode T, l'axe horizontal suit "
    "l'ordre des dates.":
        "Correlation of each image (row of the export) with each component. In T-mode, the horizontal axis follows "
        "the order of the dates.",
    "Tableau des chargements": "Table of loadings",
    "Images en entrée": "Input images",
    "de {a} à {b}": "from {a} to {b}",
    "Mode T : les composantes résument l'évolution dans le temps d'une série d'images":
        "T-mode: the components summarise how a series of images changes over time",
    # ---- autre module
    "Résultat TerrSet": "TerrSet result",
    "Module non reconnu : le contenu est repris sans indicateur supplémentaire.":
        "Unrecognised module: the content is reproduced without any extra indicator.",
    # ---- gabarits des pages
    "Page produite par <strong>{generateur}</strong> {version} le {date}. Outil indépendant, ni affilié ni approuvé "
    "par Clark Labs (éditeur de TerrSet).":
        "Page produced by <strong>{generateur}</strong> {version} on {date}. Independent tool, neither affiliated "
        "with nor endorsed by Clark Labs (the publisher of TerrSet).",
    "← Tous les rapports": "← All reports",
    "Chiffres clés": "Key figures",
    "Export d'origine : <code>{f}</code>": "Original export: <code>{f}</code>",
    " · noms et couleurs des classes : <code>{f}</code>": " · class names and colours: <code>{f}</code>",
    "Les valeurs marquées « TerrSet » sont lues dans l'export ; celles marquées « calculé » sont dérivées par "
    "terrset2html.":
        "Values marked “TerrSet” are read from the export; those marked “calculated” are derived by terrset2html.",
    "Transposer": "Transpose",
    "Échanger lignes et colonnes": "Swap rows and columns",
    "Télécharger en image PNG": "Download as a PNG image",
    "Télécharger le tableau en CSV": "Download the table as CSV",
    "Tableau détaillé : effectifs, totaux et erreurs": "Detailed table: counts, totals and errors",
    "Tableau détaillé : effectifs, totaux": "Detailed table: counts and totals",
    "index des rapports": "report index",
    "{n} export mis en forme": "{n} export formatted",
    "{n} exports mis en forme": "{n} exports formatted",
    ", {n} fichier ignoré": ", {n} file skipped",
    ", {n} fichiers ignorés": ", {n} files skipped",
    "Rapports": "Reports",
    "Dossier": "Folder",
    "Module": "Module",
    "Rapport": "Report",
    "Fichiers ignorés": "Skipped files",
    "Cliquez sur un en-tête pour trier la liste.": "Click a header to sort the list.",
    "Rapports TerrSet : {nom}": "TerrSet reports: {nom}",
    "Rapports TerrSet": "TerrSet reports",
    "page déjà produite par terrset2html": "page already produced by terrset2html",
    "erreur de lecture : {e}": "read error: {e}",
    "pas un export TerrSet reconnu": "not a recognised TerrSet export",
    # ---- application
    "Application terrset2html": "terrset2html application",
    "← Mettre en forme un autre export": "← Format another export",
    "Tout enregistrer (.zip)": "Save all (.zip)",
    "Enregistrer la page (.html)": "Save the page (.html)",
    "Langue": "Language",
    "terrset2html · mettre en forme un export TerrSet": "terrset2html · format a TerrSet export",
    "mise en forme des résultats": "result formatting",
    "Déposez un fichier HTML enregistré par TerrSet, récupérez une page lisible.":
        "Drop an HTML file saved by TerrSet, get a readable page.",
    "Rien n'a pu être mis en forme.": "Nothing could be formatted.",
    "Export TerrSet": "TerrSet export",
    "Glissez ici l'export HTML de TerrSet": "Drop the TerrSet HTML export here",
    "ou cliquez pour le choisir · plusieurs fichiers à la fois possibles · {n} Mo au plus":
        "or click to choose it · several files at once are fine · {n} MB at most",
    "Style de la page": "Page style",
    "Couleurs des matrices": "Matrix colours",
    "rouge pour les matrices de confusion, vert pour les tableaux croisés":
        "red for confusion matrices, green for cross-tabulations",
    "auto": "auto",
    "rouge": "red",
    "vert": "green",
    "bleu": "blue",
    "violet": "purple",
    "Noms des classes": "Class names",
    "facultatif": "optional",
    "Choisir un fichier": "Choose a file",
    "aucun fichier": "no file",
    "Retirer ce fichier": "Remove this file",
    "Un <code>classes.toml</code> donne un nom et une couleur à chaque numéro de classe.":
        "A <code>classes.toml</code> gives each class number a name and a colour.",
    "Mettre en forme": "Format",
    "Mode d'emploi": "How it works",
    "Dans TerrSet, ouvrez le résultat du module (ERRMAT, DECISIONFOREST, MAKESIG, AREA, CROSSTAB, PCA…) et "
    "enregistrez-le avec <em>Save to File</em>.":
        "In TerrSet, open the module result (ERRMAT, DECISIONFOREST, MAKESIG, AREA, CROSSTAB, PCA…) and save it "
        "with <em>Save to File</em>.",
    "Déposez le fichier ci-dessus : la page mise en forme s'ouvre aussitôt.":
        "Drop the file above: the formatted page opens straight away.",
    "Téléchargez chaque figure ou tableau en PNG ou en CSV, ou enregistrez la page entière : c'est un seul fichier "
    "HTML, lisible hors ligne.":
        "Download any figure or table as PNG or CSV, or save the whole page: it is a single HTML file that works "
        "offline.",
    "Les classes ne sont que des numéros dans les exports de TerrSet. Un fichier <code>classes.toml</code> leur donne "
    "un nom et une couleur, par exemple <code>[classes.1]</code> puis <code>nom = \"Eau\"</code> et "
    "<code>couleur = \"#2166AC\"</code>. Les fichiers déposés sont lus sur cet ordinateur et ne sont pas conservés.":
        "Classes are only numbers in TerrSet exports. A <code>classes.toml</code> file gives them a name and a colour, "
        "for example <code>[classes.1]</code> then <code>nom = \"Eau\"</code>, <code>nom_en = \"Water\"</code> and "
        "<code>couleur = \"#2166AC\"</code>. Dropped files are read on this computer and are not kept.",
    "Mis en forme pendant cette session": "Formatted during this session",
    "Export": "Export",
    "{n} fichiers : mise en forme": "Formatting {n} files",
    "{n} : mise en forme": "Formatting {n}",
    "application locale. Les pages produites restent en mémoire jusqu'à l'arrêt de l'application.":
        "local application. The pages produced stay in memory until the application is stopped.",
    "Exports mis en forme": "Formatted exports",
    "lecture impossible ({e})": "could not be read ({e})",
    "ce n'est pas un export TerrSet reconnu": "this is not a recognised TerrSet export",
    "envoi trop gros (plus de {n} Mo)": "upload too large (more than {n} MB)",
    "aucun fichier reçu : choisissez un export HTML de TerrSet": "no file received: choose a TerrSet HTML export",
    "illisible ({e})": "unreadable ({e})",
    "Introuvable": "Not found",
    "Page introuvable (l'application a peut-être été relancée).": "Page not found (the application may have been restarted).",
    "Retour à l'accueil": "Back to the home page",
}
