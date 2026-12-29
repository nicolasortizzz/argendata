"""argendata: datos financieros argentinos en una línea de Python."""

from __future__ import annotations

from argendata import bcra
from argendata._http import clear_cache, get_timeout, set_cache_enabled, set_timeout
from argendata.bonos import bono_historico, bonos, letras
from argendata.cedears import cedear, cedear_historico, cedear_usd, cedears
from argendata.dolar import brecha, dolar, dolar_historico, dolares
from argendata.exceptions import (
    ArgendataError,
    CasaDesconocidaError,
    DependenciaOpcionalError,
    FuenteError,
    ParametroInvalidoError,
)
from argendata.inflacion import inflacion, ipc
from argendata.riesgo import riesgo_pais, riesgo_pais_actual, riesgo_pais_ultimo

__version__ = "0.1.0"

__all__ = [
    "ArgendataError",
    "CasaDesconocidaError",
    "DependenciaOpcionalError",
    "FuenteError",
    "ParametroInvalidoError",
    "__version__",
    "bcra",
    "bono_historico",
    "bonos",
    "brecha",
    "cedear",
    "cedear_historico",
    "cedear_usd",
    "cedears",
    "clear_cache",
    "dolar",
    "dolar_historico",
    "dolares",
    "get_timeout",
    "inflacion",
    "ipc",
    "letras",
    "riesgo_pais",
    "riesgo_pais_actual",
    "riesgo_pais_ultimo",
    "set_cache_enabled",
    "set_timeout",
]
