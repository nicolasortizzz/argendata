"""Helpers de fechas, alias y DataFrames."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import pandas as pd

from argendata.exceptions import CasaDesconocidaError, ParametroInvalidoError

CASAS_DOLAR: dict[str, str] = {
    "oficial": "oficial",
    "blue": "blue",
    "mep": "bolsa",
    "bolsa": "bolsa",
    "ccl": "contadoconliqui",
    "contado con liqui": "contadoconliqui",
    "contadoconliqui": "contadoconliqui",
    "liquida": "contadoconliqui",
    "cripto": "cripto",
    "tarjeta": "tarjeta",
    "mayorista": "mayorista",
    "solidario": "solidario",
}

CASAS_PUBLICAS = (
    "oficial",
    "mep",
    "ccl",
    "blue",
    "cripto",
    "tarjeta",
    "mayorista",
)


def normalizar_casa(casa: str) -> str:
    """Traduce alias (mep, ccl) al identificador de las fuentes."""
    if not isinstance(casa, str) or not casa.strip():
        raise ParametroInvalidoError("Indicá una casa de dólar, por ejemplo 'mep' o 'blue'.")
    clave = " ".join(casa.strip().lower().replace("_", " ").replace("-", " ").split())
    if clave not in CASAS_DOLAR:
        opciones = ", ".join(CASAS_PUBLICAS)
        raise CasaDesconocidaError(
            f"Casa de dólar desconocida: {casa!r}. Probá con: {opciones}."
        )
    return CASAS_DOLAR[clave]


def parse_fecha(valor: str | date | datetime | None, *, nombre: str) -> date | None:
    """Acepta YYYY-MM-DD, date o datetime."""
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str):
        texto = valor.strip()
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(texto, fmt).date()
            except ValueError:
                continue
    raise ParametroInvalidoError(
        f"{nombre} tiene que ser una fecha YYYY-MM-DD. Recibí: {valor!r}."
    )


def filtrar_fechas(
    df: pd.DataFrame,
    *,
    columna: str,
    desde: str | date | datetime | None,
    hasta: str | date | datetime | None,
) -> pd.DataFrame:
    """Filtra un DataFrame por rango de fechas inclusive."""
    inicio = parse_fecha(desde, nombre="desde")
    fin = parse_fecha(hasta, nombre="hasta")
    if inicio and fin and inicio > fin:
        raise ParametroInvalidoError("'desde' no puede ser posterior a 'hasta'.")
    if df.empty:
        return df
    out = df.copy()
    serie = pd.to_datetime(out[columna])
    if inicio is not None:
        out = out[serie >= pd.Timestamp(inicio)]
        serie = pd.to_datetime(out[columna])
    if fin is not None:
        out = out[serie <= pd.Timestamp(fin)]
    return out.reset_index(drop=True)


def a_numero(valor: Any) -> float | None:
    if valor is None or valor == "":
        return None
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None
