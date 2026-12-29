"""CEDEARs: padrón con ratios, precios locales y subyacente."""

from __future__ import annotations

from datetime import date, datetime
from io import StringIO

import pandas as pd

from argendata._http import get_json, get_text
from argendata._util import filtrar_fechas
from argendata.exceptions import (
    DependenciaOpcionalError,
    FuenteError,
    ParametroInvalidoError,
)

# Padrón comunitario con ticker, nombre y ratio. La fuente canónica de
# ratios sigue siendo Comafi / BYMA; este JSON se actualiza desde ese padrón.
RATIOS_URL = "https://ferminrp.github.io/google-sheets-argento/api/cedears.json"
# Listado vivo alternativo, con precios y ratios, por si el padrón no responde.
CEDEARS_CSV = "https://cedears.com/cedears.csv"
PRECIOS_LIVE = "https://data912.com/live/arg_cedears"
HISTORICO = "https://data912.com/historical/cedears/{ticker}"


def cedears(*, solo_con_precio: bool = False) -> pd.DataFrame:
    """Lista de CEDEARs con ratio y último precio en pesos en BYMA.

    Parameters
    ----------
    solo_con_precio:
        Si es True, descarta papeles del padrón sin cotización live.
    """
    padron = _padron()
    precios = _precios_live()
    # El panel live también trae especies C/D. El padrón usa el ticker en pesos.
    precios_ars = precios[~precios["ticker"].str.endswith(("C", "D"), na=False)].copy()
    # Reponer tickers reales del padrón que terminan en C o D (p. ej. GOLD).
    en_padron = set(padron["ticker"])
    precios_padron = precios[precios["ticker"].isin(en_padron)]
    precios_ars = (
        pd.concat([precios_ars, precios_padron], ignore_index=True)
        .drop_duplicates("ticker", keep="last")
    )
    df = padron.merge(precios_ars, on="ticker", how="left")
    if solo_con_precio:
        df = df[df["ultimo"].notna()]
    df["fuente_ratio"] = padron.attrs.get("fuente", "padron")
    df["fuente_precio"] = "data912.com"
    return df.sort_values("ticker").reset_index(drop=True)


def cedear(ticker: str) -> pd.DataFrame:
    """Ficha de un CEDEAR: ratio, precio ARS y especies C/D si cotizan."""
    simbolo = _ticker(ticker)
    padron = _padron()
    precios = _precios_live()
    especies = [simbolo, f"{simbolo}C", f"{simbolo}D"]
    hit = precios[precios["ticker"].isin(especies)].copy()
    meta = padron[padron["ticker"] == simbolo]
    if hit.empty and meta.empty:
        raise ParametroInvalidoError(f"No encontré el CEDEAR {simbolo}.")
    if hit.empty:
        hit = meta.copy()
        return hit.reset_index(drop=True)
    if not meta.empty:
        fila = meta.iloc[0]
        hit["nombre"] = fila.get("nombre")
        hit["ratio"] = fila.get("ratio")
        hit["mercado"] = fila.get("mercado")
        hit["ticker_origen"] = fila.get("ticker_origen")
    hit["fuente_precio"] = "data912.com"
    return hit.reset_index(drop=True)


def cedear_historico(
    ticker: str,
    desde: str | date | datetime | None = None,
    hasta: str | date | datetime | None = None,
) -> pd.DataFrame:
    """Histórico diario de un CEDEAR en pesos (data912)."""
    simbolo = _ticker(ticker)
    url = HISTORICO.format(ticker=simbolo)
    payload = get_json(url, ttl=1800)
    if not isinstance(payload, list) or not payload:
        raise FuenteError(
            f"No hay histórico de CEDEAR para {simbolo}.",
            url=url,
        )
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


def cedear_usd(
    ticker: str,
    *,
    periodo: str = "1mo",
) -> pd.DataFrame:
    """Precio del subyacente en USD vía yfinance.

    Requiere el extra ``pip install argendata[yfinance]``.
    El ticker de Yahoo es el del mercado de origen (AAPL), no AAPL.BA.
    """
    simbolo = _ticker(ticker)
    try:
        import yfinance as yf
    except ImportError as exc:
        raise DependenciaOpcionalError(
            "cedear_usd necesita yfinance. Instalalo con: pip install 'argendata[yfinance]'."
        ) from exc

    padron = _padron()
    origen = simbolo
    fila = padron[padron["ticker"] == simbolo]
    if not fila.empty and pd.notna(fila.iloc[0].get("ticker_origen")):
        origen = str(fila.iloc[0]["ticker_origen"])

    historia = yf.Ticker(origen).history(period=periodo, auto_adjust=False)
    if historia is None or historia.empty:
        raise FuenteError(f"yfinance no devolvió precios para {origen}.")
    df = historia.reset_index()
    fecha_col = "Date" if "Date" in df.columns else df.columns[0]
    out = pd.DataFrame(
        {
            "fecha": pd.to_datetime(df[fecha_col]).dt.tz_localize(None),
            "ticker": simbolo,
            "ticker_origen": origen,
            "apertura": df.get("Open"),
            "maximo": df.get("High"),
            "minimo": df.get("Low"),
            "cierre": df.get("Close"),
            "volumen": df.get("Volume"),
            "fuente": "yahoo finance / yfinance",
        }
    )
    out = out.dropna(subset=["cierre"])
    return out.reset_index(drop=True)


def _padron() -> pd.DataFrame:
    try:
        payload = get_json(RATIOS_URL, ttl=86400)
        items = payload.get("items") if isinstance(payload, dict) else payload
        if isinstance(items, list) and items:
            filas = []
            for item in items:
                ticker = str(item.get("Cedears") or item.get("ticker") or "").strip()
                if not ticker:
                    continue
                filas.append(
                    {
                        "ticker": ticker,
                        "nombre": item.get("Name") or item.get("nombre"),
                        "mercado": item.get("Market") or item.get("mercado"),
                        "ratio": _parse_ratio(item.get("Ratio") or item.get("ratio")),
                        "ticker_origen": item.get("TickerOriginal")
                        or item.get("ticker_original")
                        or ticker,
                    }
                )
            if filas:
                df = pd.DataFrame(filas).drop_duplicates("ticker")
                df.attrs["fuente"] = "comafi/byma via google-sheets-argento"
                return df
    except FuenteError:
        pass

    texto = get_text(CEDEARS_CSV, ttl=3600)
    csv = pd.read_csv(StringIO(texto))
    if csv.empty:
        raise FuenteError("No pude armar el padrón de CEDEARs.", url=CEDEARS_CSV)
    rename = {
        "Ticker": "ticker",
        "Empresa": "nombre",
        "Mercado": "mercado",
        "Ratio": "ratio",
        "Ticker original": "ticker_origen",
    }
    csv = csv.rename(columns=rename)
    faltan = [c for c in ("ticker", "ratio") if c not in csv.columns]
    if faltan:
        raise FuenteError("El CSV de CEDEARs no tiene las columnas esperadas.", url=CEDEARS_CSV)
    csv["ratio"] = csv["ratio"].map(_parse_ratio)
    keep = [c for c in ("ticker", "nombre", "mercado", "ratio", "ticker_origen") if c in csv.columns]
    df = csv[keep].drop_duplicates("ticker")
    df.attrs["fuente"] = "cedears.com"
    return df


def _precios_live() -> pd.DataFrame:
    payload = get_json(PRECIOS_LIVE, ttl=60)
    if not isinstance(payload, list) or not payload:
        raise FuenteError("data912 no devolvió precios de CEDEARs.", url=PRECIOS_LIVE)
    df = pd.DataFrame(payload).rename(
        columns={
            "symbol": "ticker",
            "px_bid": "compra",
            "px_ask": "venta",
            "c": "ultimo",
            "v": "volumen",
            "pct_change": "variacion_pct",
            "q_bid": "cant_compra",
            "q_ask": "cant_venta",
        }
    )
    keep = [
        c
        for c in (
            "ticker",
            "compra",
            "venta",
            "ultimo",
            "volumen",
            "variacion_pct",
        )
        if c in df.columns
    ]
    df = df[keep]
    for col in ("compra", "venta", "ultimo", "volumen", "variacion_pct"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _parse_ratio(valor: object) -> float | None:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    texto = str(valor).strip().replace(",", ".")
    if not texto or texto.lower() in {"variable", "nan", "none", "-"}:
        return None
    if ":" in texto:
        texto = texto.split(":", 1)[0]
    try:
        return float(texto)
    except ValueError:
        return None


def _ticker(ticker: str) -> str:
    if not isinstance(ticker, str) or not ticker.strip():
        raise ParametroInvalidoError("Indicá un ticker de CEDEAR, por ejemplo 'AAPL'.")
    return ticker.strip().upper()
