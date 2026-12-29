"""Inflación INDEC: IPC mensual, interanual e índice."""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd

from argendata._http import get_json
from argendata._util import filtrar_fechas
from argendata.exceptions import FuenteError, ParametroInvalidoError

INFLACION_MENSUAL = "https://api.argentinadatos.com/v1/finanzas/indices/inflacion"
INFLACION_INTERANUAL = (
    "https://api.argentinadatos.com/v1/finanzas/indices/inflacionInteranual"
)
IPC_SERIES = "https://api.argentinadatos.com/v1/finanzas/indices/ipc/series"

_TIPOS = {"mensual", "interanual", "ambas"}


def inflacion(
    tipo: str = "ambas",
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Inflación INDEC (IPC nacional).

    Parameters
    ----------
    tipo:
        ``mensual``, ``interanual`` o ``ambas`` (default).
    desde, hasta:
        Fechas inclusive. Las series vienen con el último día de cada mes.

    Returns
    -------
    pandas.DataFrame
        Columnas según ``tipo``: fecha, mensual, interanual, fuente.
    """
    clave = tipo.strip().lower()
    if clave not in _TIPOS:
        raise ParametroInvalidoError(
            "tipo tiene que ser 'mensual', 'interanual' o 'ambas'."
        )

    mensual = _serie_simple(INFLACION_MENSUAL, "mensual")
    interanual = _serie_simple(INFLACION_INTERANUAL, "interanual")

    if clave == "mensual":
        df = mensual
    elif clave == "interanual":
        df = interanual
    else:
        df = mensual.merge(interanual.drop(columns=["fuente"]), on="fecha", how="outer")
        df["fuente"] = "indec / argentinadatos.com"

    df = df.sort_values("fecha").reset_index(drop=True)
    return filtrar_fechas(df, columna="fecha", desde=desde, hasta=hasta)


def ipc(
    region: str = "nacional",
    apertura: str = "ipc-0",
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Serie del IPC INDEC (base diciembre 2016 = 100).

    Parameters
    ----------
    region:
        nacional, gba, pampeana, noreste, noroeste, cuyo, patagonia.
    apertura:
        ``ipc-0`` es el nivel general. Otras aperturas siguen el catálogo
        de ArgentinaDatos / INDEC.
    """
    payload = get_json(IPC_SERIES, ttl=86400, timeout=40)
    if not isinstance(payload, list) or not payload:
        raise FuenteError("ArgentinaDatos no devolvió series de IPC.", url=IPC_SERIES)

    region_id = region.strip().lower()
    apertura_id = apertura.strip()
    filas = [
        item
        for item in payload
        if str(item.get("regionId", "")).lower() == region_id
        and str(item.get("aperturaId", "")) == apertura_id
    ]
    if not filas:
        raise ParametroInvalidoError(
            f"No hay IPC para region={region!r} y apertura={apertura!r}."
        )

    df = pd.DataFrame(filas).rename(
        columns={
            "periodo": "periodo",
            "regionId": "region",
            "aperturaId": "apertura",
            "indice": "indice",
            "vm": "mensual",
            "via": "interanual",
            "vacum": "acumulada",
        }
    )
    df["fecha"] = pd.to_datetime(df["periodo"] + "-01") + pd.offsets.MonthEnd(0)
    for col in ("indice", "mensual", "interanual", "acumulada"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["fuente"] = "indec / argentinadatos.com"
    df = df[
        [
            "fecha",
            "periodo",
            "region",
            "apertura",
            "indice",
            "mensual",
            "interanual",
            "acumulada",
            "fuente",
        ]
    ].sort_values("fecha")
    return filtrar_fechas(df, columna="fecha", desde=desde, hasta=hasta)


def _serie_simple(url: str, columna: str) -> pd.DataFrame:
    payload = get_json(url, ttl=3600)
    if not isinstance(payload, list) or not payload:
        raise FuenteError(f"No se pudo leer la serie de inflación en {url}.", url=url)
    df = pd.DataFrame(payload)
    if "fecha" not in df.columns or "valor" not in df.columns:
        raise FuenteError(f"La serie de inflación no tiene fecha/valor: {url}.", url=url)
    df = df.rename(columns={"valor": columna})
    df["fecha"] = pd.to_datetime(df["fecha"])
    df[columna] = pd.to_numeric(df[columna], errors="coerce")
    df["fuente"] = "indec / argentinadatos.com"
    return df[["fecha", columna, "fuente"]]
