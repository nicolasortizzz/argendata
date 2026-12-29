"""Riesgo país (EMBI Argentina)."""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd

from argendata._http import get_json
from argendata._util import filtrar_fechas
from argendata.exceptions import FuenteError

HISTORICO = "https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais"
ULTIMO = "https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais/ultimo"
ACTUAL = "https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais/actual"


def riesgo_pais(
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Serie histórica de riesgo país, en puntos básicos."""
    payload = get_json(HISTORICO, ttl=1800)
    if not isinstance(payload, list) or not payload:
        raise FuenteError("ArgentinaDatos no devolvió riesgo país.", url=HISTORICO)
    df = pd.DataFrame(payload)
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df["fuente"] = "argentinadatos.com"
    df = df[["fecha", "valor", "fuente"]].sort_values("fecha").reset_index(drop=True)
    return filtrar_fechas(df, columna="fecha", desde=desde, hasta=hasta)


def riesgo_pais_ultimo() -> pd.DataFrame:
    """Último cierre publicado de riesgo país."""
    return _punto(ULTIMO, ttl=300)


def riesgo_pais_actual() -> pd.DataFrame:
    """Valor de riesgo país del día, consultado en tiempo casi real."""
    return _punto(ACTUAL, ttl=120)


def _punto(url: str, *, ttl: float) -> pd.DataFrame:
    payload = get_json(url, ttl=ttl)
    if not isinstance(payload, dict) or "valor" not in payload:
        raise FuenteError("La fuente no devolvió un punto de riesgo país.", url=url)
    fila = {
        "fecha": pd.to_datetime(payload.get("fecha")),
        "valor": payload.get("valor"),
        "variacion_pct": payload.get("variacionPorcentual"),
        "actualizado": payload.get("fechaActualizacion"),
        "fuente": "argentinadatos.com",
    }
    return pd.DataFrame([fila])
