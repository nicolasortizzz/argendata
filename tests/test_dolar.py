from __future__ import annotations

import pandas as pd
import pytest

import importlib

from argendata import brecha, dolar, dolar_historico

dolar_mod = importlib.import_module("argendata.dolar")
from argendata.exceptions import CasaDesconocidaError, FuenteError


ACTUAL = [
    {
        "moneda": "USD",
        "casa": "oficial",
        "nombre": "Oficial",
        "compra": 1000,
        "venta": 1050,
        "fechaActualizacion": "2026-12-28T21:55:00.000Z",
    },
    {
        "moneda": "USD",
        "casa": "blue",
        "nombre": "Blue",
        "compra": 1100,
        "venta": 1120,
        "fechaActualizacion": "2026-12-28T22:18:00.000Z",
    },
    {
        "moneda": "USD",
        "casa": "bolsa",
        "nombre": "Bolsa",
        "compra": 1040,
        "venta": 1045,
        "fechaActualizacion": "2026-12-28T22:18:00.000Z",
    },
]


def test_dolar_todas(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dolar_mod, "get_json", lambda url, ttl=60: ACTUAL)
    df = dolar()
    assert list(df["casa"]) == ["oficial", "blue", "mep"]
    assert df.loc[df["casa"] == "mep", "venta"].iloc[0] == 1045
    assert "casa_id" not in df.columns


def test_dolar_mep_usa_casa_bolsa(monkeypatch: pytest.MonkeyPatch) -> None:
    visto: dict[str, str] = {}

    def fake(url: str, ttl: float = 60):
        visto["url"] = url
        return ACTUAL[2]

    monkeypatch.setattr(dolar_mod, "get_json", fake)
    df = dolar("mep")
    assert visto["url"].endswith("/bolsa")
    assert df.iloc[0]["casa"] == "mep"
    assert df.iloc[0]["venta"] == 1045


def test_dolar_casa_invalida() -> None:
    with pytest.raises(CasaDesconocidaError, match="desconocida"):
        dolar("bluechip")


def test_dolar_historico_filtra_fechas(monkeypatch: pytest.MonkeyPatch) -> None:
    serie = [
        {"casa": "blue", "compra": 100, "venta": 110, "fecha": "2024-01-02"},
        {"casa": "blue", "compra": 200, "venta": 210, "fecha": "2024-06-01"},
        {"casa": "blue", "compra": 300, "venta": 310, "fecha": "2025-01-01"},
    ]
    monkeypatch.setattr(dolar_mod, "get_json", lambda url, ttl=3600: serie)
    df = dolar_historico("blue", desde="2024-01-01", hasta="2024-12-31")
    assert len(df) == 2
    assert df["venta"].tolist() == [110, 210]
    assert pd.api.types.is_datetime64_any_dtype(df["fecha"])


def test_dolar_payload_invalido(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dolar_mod, "get_json", lambda url, ttl=60: {"oops": True})
    with pytest.raises(FuenteError):
        dolar()


def test_brecha_actual(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake(url: str, ttl: float = 60):
        if url.endswith("/blue"):
            return ACTUAL[1]
        if url.endswith("/oficial"):
            return ACTUAL[0]
        raise AssertionError(url)

    monkeypatch.setattr(dolar_mod, "get_json", fake)
    df = brecha("blue", "oficial")
    assert df.iloc[0]["brecha_pct"] == pytest.approx((1120 / 1050 - 1) * 100)
