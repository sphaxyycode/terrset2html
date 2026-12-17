import ast
import re
from pathlib import Path

import pytest

import terrset_html
from terrset_html.cli import main
from terrset_html.figure import PALETTES
from terrset_html.langues import EN, T, en_langue, langue
from terrset_html.modules.area import UNITES
from terrset_html.modules.decisionforest import LIBELLES
from terrset_html.nombres import fmt, fmt_pc

PAQUET = Path(terrset_html.__file__).parent


def test_nombres_selon_la_langue():
    assert fmt(1234.5, 1) == "1\u00a0234,5" and fmt(0.949, 1, pourcent=True) == "94,9\u00a0%"
    with en_langue("en"):
        assert fmt(1234.5, 1) == "1,234.5" and fmt(0.949, 1, pourcent=True) == "94.9%" and fmt_pc(94.1, 2) == "94.10%"
    assert langue() == "fr"
    with pytest.raises(ValueError):
        with en_langue("de"):
            pass


def textes_du_code():
    """Tous les textes passés à T ou TM, dans le code et dans les gabarits."""
    for f in PAQUET.rglob("*.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") in ("T", "TM"):
                if n.args and isinstance(n.args[0], ast.Constant):
                    yield f.name, n.args[0].value
    for f in (PAQUET / "gabarits").glob("*.html"):
        for appel in re.findall(r"\bTM?\((.*?)\)(?: |\||\.|<|$)", f.read_text(encoding="utf-8"), re.M):
            for t in re.findall(r'(?<![=\w])"((?:[^"\\]|\\.)*)"|^\'((?:[^\'\\]|\\.)*)\'', appel):
                yield f.name, (t[0] or t[1]).replace("\\'", "'")


def test_tout_est_traduit():
    trouves = list(textes_du_code())
    assert len(trouves) > 150
    manquants = [(f, t) for f, t in trouves if t not in EN]
    manquants += [t for t in list(LIBELLES.values()) + list(PALETTES) if t not in EN]
    assert not manquants
    assert UNITES["cells"] in EN
    for fr, en in EN.items():  # mêmes champs {…} des deux côtés
        assert set(re.findall(r"{\w+}", fr)) == set(re.findall(r"{\w+}", en)), fr


def test_pages_en_anglais(tmp_path, ex):
    f = ex("tallinn/errmat_VALIDATION_CARTE_OCS_RF.html")
    assert main([str(f.parent), "-o", str(tmp_path), "-q", "--langue", "en"]) == 0
    html = (tmp_path / f.name).read_text(encoding="utf-8")
    assert '<html lang="en">' in html
    assert "Overall accuracy" in html and "94.9%" in html and "1,234" in html
    assert "Grassland and cropland" in html and "Prairies" not in html   # nom_en de classes.toml
    assert "Précision" not in html and "Télécharger" not in html
    assert "report index" in (tmp_path / "index.html").read_text(encoding="utf-8")
    assert T("Classe") == "Classe"   # la langue ne fuit pas après l'appel
