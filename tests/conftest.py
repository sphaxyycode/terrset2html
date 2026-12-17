from pathlib import Path

import pytest

EXEMPLES = Path(__file__).resolve().parent.parent / "exemples" / "exports"


@pytest.fixture
def ex():
    """Chemin d'un export d'exemple : ex('tallinn/RF.html')."""
    return lambda nom: EXEMPLES / nom
