import re

from terrset_html.cli import main


def test_dossier_complet(tmp_path, ex):
    racine = ex("tallinn").parent
    assert main([str(racine), "-o", str(tmp_path), "-q", "--csv"]) == 0
    pages = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.html"))
    assert "index.html" in pages
    assert "tallinn/errmat_VALIDATION_CARTE_OCS_RF.html" in pages
    assert len(pages) == 11  # 10 exports + index
    assert list(tmp_path.rglob("*.csv"))
    for p in tmp_path.rglob("*.html"):
        html = p.read_text(encoding="utf-8")
        assert '<meta charset="utf-8">' in html
        # page autonome : aucune feuille de style ni aucun script externe
        assert not re.search(r'<(script|link)[^>]+(src|href)="https?:', html)
    index = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "Matrice de confusion" in index


def test_fichier_seul_et_pages_deja_produites(tmp_path, ex):
    assert main([str(ex("tallinn/RF.html")), "-o", str(tmp_path), "-q"]) == 0
    sortie = tmp_path / "RF.html"
    assert sortie.exists()
    # relancer sur le dossier de sortie : la page produite est reconnue et ignorée
    assert main([str(tmp_path), "-o", str(tmp_path / "bis"), "-q"]) == 0
    assert not (tmp_path / "bis" / "RF.html").exists()
