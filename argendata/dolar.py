"""Cotizaciones de dólar: actual e histórico."""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd

from argendata._http import get_json
from argendata._util import (
    CASAS_PUBLICAS,
    filtrar_fechas,
    normalizar_casa,
)
from argendata.exceptions import FuenteError

DOLARAPI_TODAS = "https://dolarapi.com/v1/dolares"
DOLARAPI_CASA = "https://dolarapi.com/v1/dolares/{casa}"
ARGENTINADATOS_CASA = "https://api.argentinadatos.com/v1/cotizaciones/dolares/{casa}"
ARGENTINADATOS_TODAS = "https://api.argentinadatos.com/v1/cotizaciones/dolares"

_NOMBRES = {
    "oficial": "Oficial",
    "blue": "Blue",
    "bolsa": "MEP",
    "contadoconliqui": "CCL",
    "cripto": "Cripto",
    "tarjeta": "Tarjeta",
    "mayorista": "Mayorista",
    "solidario": "Solidario",
}


def dolar(casa: str | None = None) -> pd.DataFrame:
    """Cotización actual del dólar.

    Parameters
    ----------
    casa:
        ``None`` devuelve todas las casas. Alias aceptados: oficial, mep
        (o bolsa), ccl, blue, cripto, tarjeta, mayorista.

    Returns
    -------
    pandas.DataFrame
        Columnas: casa, nombre, compra, venta, fecha, fuente.

    Examples
    --------
    >>> import argendata as ad
    >>> ad.dolar("mep")  # doctest: +SKIP
    """
    if casa is None:
        payload = get_json(DOLARAPI_TODAS, ttl=60)
        if not isinstance(payload, list) or not payload:
            raise FuenteError("DolarApi no devolvió cotizaciones.", url=DOLARAPI_TODAS)
        filas = [_fila_actual(item) for item in payload]
        df = pd.DataFrame(filas)
        orden = {nombre: i for i, nombre in enumerate(_orden_casas())}
        df["_orden"] = df["casa_id"].map(lambda x: orden.get(x, 99))
        df = df.sort_values(["_orden", "casa"]).drop(columns=["_orden", "casa_id"])
        return df.reset_index(drop=True)

    casa_id = normalizar_casa(casa)
    url = DOLARAPI_CASA.format(casa=casa_id)
    payload = get_json(url, ttl=60)
    if not isinstance(payload, dict):
        raise FuenteError(f"DolarApi no devolvió la casa {casa_id}.", url=url)
    return pd.DataFrame([_fila_actual(payload)]).drop(columns=["casa_id"])


def dolares() -> pd.DataFrame:
    """Alias de :func:`dolar` sin argumentos: todas las casas actuales."""
    return dolar()


def dolar_historico(
    casa: str,
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Serie histórica diaria de una casa de dólar.

    La fuente es ArgentinaDatos, que publica el histórico de Ambito/otras
    mesas públicas. El último día puede ir un día atrás respecto de la
    cotización en vivo.

    Parameters
    ----------
    casa:
        oficial, mep, ccl, blue, cripto, tarjeta o mayorista.
    desde, hasta:
        Fechas inclusive, ``YYYY-MM-DD``.
    """
    casa_id = normalizar_casa(casa)
    url = ARGENTINADATOS_CASA.format(casa=casa_id)
    payload = get_json(url, ttl=3600)
    if not isinstance(payload, list):
        raise FuenteError(
            f"ArgentinaDatos no devolvió el histórico de {casa_id}.",
            url=url,
        )
    filas = []
    for item in payload:
        filas.append(
            {
                "fecha": item.get("fecha"),
                "casa": _alias_publico(casa_id),
                "compra": item.get("compra"),
                "venta": item.get("venta"),
                "fuente": "argentinadatos.com",
            }
        )
    df = pd.DataFrame(filas)
    if df.empty:
        return df
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["compra"] = pd.to_numeric(df["compra"], errors="coerce")
    df["venta"] = pd.to_numeric(df["venta"], errors="coerce")
    df = df.sort_values("fecha").reset_index(drop=True)
    return filtrar_fechas(df, columna="fecha", desde=desde, hasta=hasta)


def brecha(
    casa: str = "blue",
    contra: str = "oficial",
    *,
    historico: bool = False,
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Brecha porcentual entre dos casas: ``(casa / contra - 1) * 100``.

    Con ``historico=False`` usa la punta vendedora actual. Con
    ``historico=True`` cruza las series diarias por fecha.
    """
    if not historico:
        izquierda = dolar(casa).iloc[0]
        derecha = dolar(contra).iloc[0]
        venta_a = float(izquierda["venta"])
        venta_b = float(derecha["venta"])
        valor = (venta_a / venta_b - 1.0) * 100.0 if venta_b else None
        return pd.DataFrame(
            [
                {
                    "casa": izquierda["casa"],
                    "contra": derecha["casa"],
                    "venta_casa": venta_a,
                    "venta_contra": venta_b,
                    "brecha_pct": valor,
                    "fecha": izquierda["fecha"],
                }
            ]
        )

    a = dolar_historico(casa, desde=desde, hasta=hasta)[["fecha", "venta"]].rename(
        columns={"venta": "venta_casa"}
    )
    b = dolar_historico(contra, desde=desde, hasta=hasta)[["fecha", "venta"]].rename(
        columns={"venta": "venta_contra"}
    )
    merged = a.merge(b, on="fecha", how="inner")
    merged["casa"] = normalizar_casa(casa)
    merged["contra"] = normalizar_casa(contra)
    merged["casa"] = merged["casa"].map(_alias_publico)
    merged["contra"] = merged["contra"].map(_alias_publico)
    merged["brecha_pct"] = (merged["venta_casa"] / merged["venta_contra"] - 1.0) * 100.0
    return merged[
        ["fecha", "casa", "contra", "venta_casa", "venta_contra", "brecha_pct"]
    ].reset_index(drop=True)


def _fila_actual(item: dict) -> dict:
    casa_id = str(item.get("casa", "")).strip()
    fecha = item.get("fechaActualizacion")
    return {
        "casa": _alias_publico(casa_id),
        "casa_id": casa_id,
        "nombre": item.get("nombre") or _NOMBRES.get(casa_id, casa_id),
        "compra": item.get("compra"),
        "venta": item.get("venta"),
        "fecha": pd.to_datetime(fecha, utc=True) if fecha else pd.NaT,
        "fuente": "dolarapi.com",
    }


def _alias_publico(casa_id: str) -> str:
    inverso = {
        "bolsa": "mep",
        "contadoconliqui": "ccl",
    }
    return inverso.get(casa_id, casa_id)


def _orden_casas() -> list[str]:
    return [
        "oficial",
        "blue",
        "bolsa",
        "contadoconliqui",
        "cripto",
        "tarjeta",
        "mayorista",
        "solidario",
    ]


# Reexport útil para la CLI y los tests.
CASAS = CASAS_PUBLICAS
