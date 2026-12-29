"""Principales variables del BCRA (API pública de estadísticas v4.0)."""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd

from argendata._http import get_json
from argendata._util import filtrar_fechas, parse_fecha
from argendata.exceptions import FuenteError, ParametroInvalidoError

BASE = "https://api.bcra.gob.ar/estadisticas/v4.0"
MONETARIAS = f"{BASE}/monetarias"
SERIE = f"{BASE}/monetarias/{{id_variable}}"

# IDs vigentes en la API v4.0 (categoría Principales Variables).
VARIABLES: dict[str, int] = {
    "reservas": 1,
    "tipo_cambio_minorista": 4,
    "tipo_cambio_mayorista": 5,
    "badlar": 7,
    "tm20": 8,
    "baibar": 11,
    "depositos_30_dias": 12,
    "adelantos": 13,
    "prestamos_personales": 14,
    "base_monetaria": 15,
    "circulacion_monetaria": 16,
    "inflacion_mensual": 27,
    "inflacion_interanual": 28,
    "cer": 30,
    "uva": 31,
    "uvi": 32,
    "tamar": 44,
}

_PAGE_LIMIT = 3000


def variables(categoria: str | None = "Principales Variables") -> pd.DataFrame:
    """Catálogo de variables monetarias publicadas por el BCRA.

    Por defecto filtra ``Principales Variables``. Pasá ``categoria=None``
    para traer el catálogo completo (paginado).
    """
    filas: list[dict] = []
    offset = 0
    while True:
        params: dict[str, object] = {"limit": 1000, "offset": offset}
        if categoria:
            params["categoria"] = categoria
        payload = get_json(MONETARIAS, params=params, ttl=3600)
        results = _results(payload, MONETARIAS)
        if not results:
            break
        filas.extend(results)
        metadata = payload.get("metadata", {}).get("resultset", {})
        count = int(metadata.get("count") or 0)
        offset += len(results)
        if offset >= count or len(results) < 1000:
            break
    if not filas:
        raise FuenteError("El BCRA no devolvió variables monetarias.", url=MONETARIAS)
    df = pd.DataFrame(filas)
    rename = {
        "idVariable": "id",
        "descripcion": "descripcion",
        "categoria": "categoria",
        "tipoSerie": "tipo_serie",
        "periodicidad": "periodicidad",
        "unidadExpresion": "unidad",
        "moneda": "moneda",
        "primerFechaInformada": "desde",
        "ultFechaInformada": "hasta",
        "ultValorInformado": "ultimo_valor",
    }
    df = df.rename(columns=rename)
    keep = [c for c in rename.values() if c in df.columns]
    df = df[keep]
    if "descripcion" in df.columns:
        df["descripcion"] = df["descripcion"].astype(str).str.strip()
    if "ultimo_valor" in df.columns:
        df["ultimo_valor"] = pd.to_numeric(df["ultimo_valor"], errors="coerce")
    return df.reset_index(drop=True)


def serie(
    variable: str | int,
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Serie histórica de una variable del BCRA.

    ``variable`` puede ser un id numérico o un alias: reservas,
    base_monetaria, badlar, tamar, cer, uva, inflacion_mensual, etc.
    """
    id_variable, alias = _resolver_variable(variable)
    inicio = parse_fecha(desde, nombre="desde")
    fin = parse_fecha(hasta, nombre="hasta")
    if inicio and fin and inicio > fin:
        raise ParametroInvalidoError("'desde' no puede ser posterior a 'hasta'.")

    url = SERIE.format(id_variable=id_variable)
    puntos: list[dict] = []
    offset = 0
    while True:
        params: dict[str, object] = {"limit": _PAGE_LIMIT, "offset": offset}
        if inicio:
            params["desde"] = inicio.isoformat()
        if fin:
            params["hasta"] = fin.isoformat()
        payload = get_json(url, params=params, ttl=900)
        results = _results(payload, url)
        detalle = _detalle(results)
        if not detalle:
            break
        puntos.extend(detalle)
        metadata = payload.get("metadata", {}).get("resultset", {})
        count = int(metadata.get("count") or 0)
        offset += len(detalle)
        if offset >= count:
            break
        if len(detalle) < _PAGE_LIMIT and count == 0:
            break

    if not puntos:
        raise FuenteError(
            f"El BCRA no devolvió datos para la variable {id_variable}.",
            url=url,
        )

    df = pd.DataFrame(puntos)
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df["variable"] = alias
    df["id_variable"] = id_variable
    df["fuente"] = "bcra.gob.ar"
    df = df.sort_values("fecha").drop_duplicates("fecha").reset_index(drop=True)
    df = df[["fecha", "valor", "variable", "id_variable", "fuente"]]
    return filtrar_fechas(df, columna="fecha", desde=inicio, hasta=fin)


def reservas(
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Reservas internacionales del BCRA, en millones de USD."""
    return serie("reservas", desde=desde, hasta=hasta)


def base_monetaria(
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Base monetaria, en millones de ARS."""
    return serie("base_monetaria", desde=desde, hasta=hasta)


def tasas(
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Tasas BADLAR, TM20 y TAMAR alineadas por fecha.

    Sin rango, devuelve el último año para que la consulta sea liviana.
    """
    if desde is None and hasta is None:
        hasta_ts = pd.Timestamp.today().normalize()
        desde = (hasta_ts - pd.Timedelta(days=365)).date()
        hasta = hasta_ts.date()
    badlar = serie("badlar", desde=desde, hasta=hasta)[["fecha", "valor"]].rename(
        columns={"valor": "badlar"}
    )
    tm20 = serie("tm20", desde=desde, hasta=hasta)[["fecha", "valor"]].rename(
        columns={"valor": "tm20"}
    )
    tamar = serie("tamar", desde=desde, hasta=hasta)[["fecha", "valor"]].rename(
        columns={"valor": "tamar"}
    )
    df = badlar.merge(tm20, on="fecha", how="outer").merge(tamar, on="fecha", how="outer")
    df["fuente"] = "bcra.gob.ar"
    return df.sort_values("fecha").reset_index(drop=True)


def badlar(
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Tasa BADLAR de bancos privados, en porcentaje nominal anual."""
    return serie("badlar", desde=desde, hasta=hasta)


def tamar(
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Tasa TAMAR de bancos privados, en porcentaje nominal anual."""
    return serie("tamar", desde=desde, hasta=hasta)


def _resolver_variable(variable: str | int) -> tuple[int, str]:
    if isinstance(variable, int):
        alias = next((k for k, v in VARIABLES.items() if v == variable), str(variable))
        return variable, alias
    if isinstance(variable, str) and variable.strip().isdigit():
        return _resolver_variable(int(variable.strip()))
    if not isinstance(variable, str) or not variable.strip():
        raise ParametroInvalidoError("Indicá un id o alias de variable BCRA.")
    clave = variable.strip().lower().replace("-", "_").replace(" ", "_")
    if clave not in VARIABLES:
        opciones = ", ".join(sorted(VARIABLES))
        raise ParametroInvalidoError(
            f"Variable BCRA desconocida: {variable!r}. Alias: {opciones}."
        )
    return VARIABLES[clave], clave


def _results(payload: object, url: str) -> list:
    if not isinstance(payload, dict):
        raise FuenteError("El BCRA devolvió un JSON inesperado.", url=url)
    results = payload.get("results")
    if results is None:
        raise FuenteError("El BCRA no incluyó 'results' en la respuesta.", url=url)
    if not isinstance(results, list):
        raise FuenteError("El campo 'results' del BCRA no es una lista.", url=url)
    return results


def _detalle(results: list) -> list[dict]:
    if not results:
        return []
    primero = results[0]
    if isinstance(primero, dict) and "detalle" in primero:
        detalle = primero.get("detalle") or []
        if not isinstance(detalle, list):
            return []
        return detalle
    # Algunas respuestas podrían devolver los puntos al tope.
    if isinstance(primero, dict) and "fecha" in primero:
        return results
    return []
