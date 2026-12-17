import re

from terrset_html.classes import charger
from terrset_html.cli import analyser_fichier, main
from terrset_html.figure import PALETTES, couleur, couper, figure_matrice
from terrset_html.modele import ident_html


def test_echelle_de_couleur():
    assert couleur("rouge", 0) == "#fff5f0"
    assert couleur("rouge", 1) == "#67000d"
    assert couleur("rouge", 0.5) == PALETTES["rouge"][4]
    assert couleur("vert", 2) == couleur("vert", 1)  # bornée


def test_coupure_des_libelles():
    assert couper("Sols nus et surfaces minérales", 12) == ["Sols nus et", "surfaces", "minérales"]
    assert couper("Tourbières et landes humides", 10, 2)[-1].endswith("…")


def test_ident_sans_accents():
    assert ident_html("Tableau croisé des pixels") == "tableau-croise-des-pixels"


def test_figure_errmat_comme_les_figures_du_cours(ex):
    classes = charger(ex("tallinn/classes.toml"))
    r = analyser_fichier(ex("tallinn/errmat_VALIDATION_CARTE_OCS_RF.html"), classes)
    s = r["sections"][0]
    vue = s["vues"][0]
    assert vue["nom"] == "verite" and vue["part_par"] == "ligne"  # lignes = vérité, comme les figures
    svg = str(figure_matrice(vue, s["palette"]))
    assert "Précision globale = 94,9 %" in svg
    assert "Classe réelle (vérité terrain)" in svg and "Classe prédite (CARTE_OCS_RF)" in svg
    assert "% de la classe réelle" in svg
    assert len(re.findall(r'<g class="cel"', svg)) == 49
    # diagonale foncée, texte blanc ; graduations de la barre de couleur de 0 à 100
    assert re.search(r'fill="#ffffff">835</text>', svg)
    assert all(f">{v}</text>" in svg for v in (0, 20, 40, 60, 80, 100))
    assert ">C4</text>" in svg and ">Forêt</text>" in svg
    # chaque ligne fait 100 %
    for l in vue["lignes"]:
        assert abs(sum(c["part"] for c in l["cellules"]) - 1) < 1e-9


def test_palettes_et_boutons_png(tmp_path, ex):
    assert main([str(ex("l3/ctab1.html")), "-o", str(tmp_path), "-q"]) == 0
    html = (tmp_path / "ctab1.html").read_text(encoding="utf-8")
    assert PALETTES["vert"][-1] in html          # CROSSTAB en vert par défaut
    assert 'data-action="png"' in html and 'data-nom="ctab1_tableau-croise-des-pixels"' in html
    assert main([str(ex("l3/ctab1.html")), "-o", str(tmp_path / "b"), "-q", "--palette", "bleu"]) == 0
    html = (tmp_path / "b" / "ctab1.html").read_text(encoding="utf-8")
    assert PALETTES["bleu"][-1] in html and PALETTES["vert"][-1] not in html


def test_theme_tallinn(tmp_path, ex):
    f = ex("tallinn/errmat_VALIDATION_CARTE_OCS_RF.html")
    assert main([str(f), "-o", str(tmp_path), "-q", "--style", "tallinn"]) == 0
    html = (tmp_path / f.name).read_text(encoding="utf-8")
    svg = html[html.index('<svg class="figure-svg"'):html.index("</svg>")]
    assert svg.count('width="10" height="10"') == 14   # une pastille par ligne et par colonne
    assert 'fill="#000000"' not in svg


def test_style_latex_par_defaut_et_polices_integrees(tmp_path, ex):
    assert main([str(ex("tallinn/RF.html")), "-o", str(tmp_path), "-q"]) == 0
    html = (tmp_path / "RF.html").read_text(encoding="utf-8")
    assert html.count("@font-face") == 5 and "data:font/woff2;base64," in html
    assert "T2H LM Roman" in html
    assert main([str(ex("tallinn/RF.html")), "-o", str(tmp_path / "t"), "-q", "--style", "tallinn"]) == 0
    html = (tmp_path / "t" / "RF.html").read_text(encoding="utf-8")
    assert html.count("@font-face") == 3 and "T2H Sans" in html and "T2H LM Roman" not in html
