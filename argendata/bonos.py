"""Bonos soberanos y letras: panel live e histórico.

Fuente: data912, API pública de market data. No calcula TIR ni duration:
esos campos quedan como TODO hasta tener una fuente libre y estable de
flujos y legislación.
"""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd

from argendata._http import get_json
from argendata._util import filtrar_fechas
from argendata.exceptions import FuenteError, ParametroInvalidoError

BONOS_LIVE = "https://data912.com/live/arg_bonds"
LETRAS_LIVE = "https://data912.com/live/arg_notes"
HISTORICO = "https://data912.com/historical/bonds/{ticker}"


def bonos(*, incluir_letras: bool = False) -> pd.DataFrame:
    """Panel live de bonos argentinos en BYMA.

    Parameters
    ----------
    incluir_letras:
        Si es True, agrega letras del tesoro (panel ``arg_notes``).
    """
    df = _panel(BONOS_LIVE, tipo="bono")
    if incluir_letras:
        letras = _panel(LETRAS_LIVE, tipo="letra")
        df = pd.concat([df, letras], ignore_index=True)
    return df.sort_values("ticker").reset_index(drop=True)


def letras() -> pd.DataFrame:
    """Panel live de letras del tesoro."""
    return _panel(LETRAS_LIVE, tipo="letra").sort_values("ticker").reset_index(drop=True)


def bono_historico(
    ticker: str,
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Histórico diario de un bono o letra (precio en la especie cotizada)."""
    simbolo = _ticker(ticker)
    url = HISTORICO.format(ticker=simbolo)
    payload = get_json(url, ttl=1800)
    if not isinstance(payload, list) or not payload:
        raise FuenteError(f"No hay histórico para el bono {simbolo}.", url=url)
    df = pd.DataFrame(payload).rename(
        columns={
            "date": "fecha",
            "o": "apertura",
            "h": "maximo",
            "l": "minimo",
            "c": "cierre",
            "v": "volumen",
        }
    )
    df["fecha"] = pd.to_datetime(df["fecha"])
    for col in ("apertura", "maximo", "minimo", "cierre", "volumen"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["ticker"] = simbolo
    df["fuente"] = "data912.com"
    cols = [
        "fecha",
        "ticker",
        "apertura",
        "maximo",
        "minimo",
        "cierre",
        "volumen",
        "fuente",
    ]
    df = df[[c for c in cols if c in df.columns]].sort_values("fecha")
    return filtrar_fechas(df, columna="fecha", desde=desde, hasta=hasta)


def _panel(url: str, *, tipo: str) -> pd.DataFrame:
    payload = get_json(url, ttl=60)
    if not isinstance(payload, list) or not payload:
        raise FuenteError(f"data912 no devolvió el panel de {tipo}s.", url=url)
    df = pd.DataFrame(payload).rename(
        columns={
            "symbol": "ticker",
            "px_bid": "compra",
            "px_ask": "venta",
            "c": "ultimo",
            "v": "volumen",
            "pct_change": "variacion_pct",
        }
    )
    keep = [
        c
        for c in ("ticker", "compra", "venta", "ultimo", "volumen", "variacion_pct")
        if c in df.columns
    ]
    df = df[keep].copy()
    for col in ("compra", "venta", "ultimo", "volumen", "variacion_pct"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    df["tipo"] = tipo
    df["fuente"] = "data912.com"
    return df


def _ticker(ticker: str) -> str:
    if not isinstance(ticker, str) or not ticker.strip():
        raise ParametroInvalidoError("Indicá un ticker de bono, por ejemplo 'AL30'.")
    return ticker.strip().upper()
