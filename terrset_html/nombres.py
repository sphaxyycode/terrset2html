"""Lecture des nombres de TerrSet et affichage dans la langue de la page."""

from __future__ import annotations

import math
import re

from .langues import langue

_NOMBRE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$")


def nombre(t: str | None) -> float | None:
    """'  0.107649' → 0.107649 ; '94.10%' → 94.1 ; '5428.980000' → 5428.98 ; sinon None."""
    if t is None:
        return None
    s = t.strip().replace("\xa0", "").replace(" ", "").rstrip("%")
    if not s or not _NOMBRE.match(s):
        return None
    return float(s)


def entier_ou_reel(v: float | None):
    if v is None:
        return None
    return int(v) if float(v).is_integer() else v


def fmt(v, decimales: int | None = None, pourcent: bool = False) -> str:
    """Français : « 1 234,5 » et « 94,9 % » (espaces insécables) ; anglais : « 1,234.5 » et « 94.9% »."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    if pourcent:
        v = v * 100
    if decimales is None:
        decimales = 0 if float(v).is_integer() else 2
    s = f"{v:,.{decimales}f}"
    if langue() == "fr":
        s = s.replace(",", "\u00a0").replace(".", ",")
    return _avec_pourcent(s) if pourcent else s


def _avec_pourcent(s: str) -> str:
    return s + ("%" if langue() == "en" else "\u00a0%")


def fmt_pc(v, decimales: int | None = None) -> str:
    """Comme fmt, pour une valeur déjà exprimée en pourcentage (94.9 → « 94,9 % »)."""
    return "—" if v is None else _avec_pourcent(fmt(v, decimales))


def decimales_auto(valeurs) -> int:
    """Nombre de décimales à afficher pour une série (0 si tout est entier)."""
    vals = [v for v in valeurs if v is not None]
    if all(float(v).is_integer() for v in vals):
        return 0
    m = max((abs(v) for v in vals), default=0)
    if m >= 1000:
        return 1
    if m >= 1:
        return 2
    return 4
