from __future__ import annotations

import pandas as pd
import pytest

import importlib

from argendata import bono_historico, bonos, cedear, cedear_historico, cedears

bonos_mod = importlib.import_module("argendata.bonos")
cedears_mod = importlib.import_module("argendata.cedears")
from argendata.exceptions import ParametroInvalidoError


PADRON = {
    "items": [
        {
            "Cedears": "AAPL",
            "Name": "Apple Inc.",
            "Market": "NASDAQ",
            "Ratio": "20",
            "TickerOriginal": "AAPL",
        },
        {
            "Cedears": "GOLD",
            "Name": "Barrick Gold",
            "Market": "NYSE",
            "Ratio": "10:1",
            "TickerOriginal": "GOLD",
        },
    ]
}

PRECIOS = [
    {
        "symbol": "AAPL",
        "px_bid": 29900,
        "px_ask": 30000,
        "c": 29720,
        "v": 17419,
        "pct_change": -1.97,
    },
    {
        "symbol": "AAPLD",
        "px_bid": 18.2,
        "px_ask": 18.23,
        "c": 18.2,
        "v": 6720,
        "pct_change": -0.32,
    },
    {
        "symbol": "GOLD",
        "px_bid": 100,
        "px_ask": 110,
        "c": 105,
        "v": 10,
        "pct_change": 1.0,
    },
]


def test_cedears_merge_ratio_y_precio(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_json(url: str, ttl: float = 60, timeout=None, params=None):
        if "cedears.json" in url:
            return PADRON
        if "arg_cedears" in url:
            return PRECIOS
        raise AssertionError(url)

    monkeypatch.setattr(cedears_mod, "get_json", fake_json)
    df = cedears()
    aapl = df[df["ticker"] == "AAPL"].iloc[0]
    gold = df[df["ticker"] == "GOLD"].iloc[0]
    assert aapl["ratio"] == 20
    assert aapl["ultimo"] == 29720
    assert gold["ratio"] == 10
    assert gold["ultimo"] == 105
    assert "AAPLD" not in set(df["ticker"])


def test_cedear_incluye_especie_d(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_json(url: str, ttl: float = 60, timeout=None, params=None):
        if "cedears.json" in url:
            return PADRON
        if "arg_cedears" in url:
            return PRECIOS
        raise AssertionError(url)

    monkeypatch.setattr(cedears_mod, "get_json", fake_json)
    df = cedear("aapl")
    assert set(df["ticker"]) == {"AAPL", "AAPLD"}


def test_cedear_historico(monkeypatch: pytest.MonkeyPatch) -> None:
    serie = [
        {"date": "2024-01-02", "o": 1, "h": 2, "l": 1, "c": 1.5, "v": 10},
        {"date": "2024-02-02", "o": 2, "h": 3, "l": 2, "c": 2.5, "v": 11},
    ]
    monkeypatch.setattr(cedears_mod, "get_json", lambda url, ttl=1800: serie)
    df = cedear_historico("AAPL", desde="2024-02-01")
    assert len(df) == 1
    assert df.iloc[0]["cierre"] == 2.5


def test_bonos_panel(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        bonos_mod,
        "get_json",
        lambda url, ttl=60: [
            {
                "symbol": "AL30",
                "px_bid": 87810,
                "px_ask": 87900,
                "c": 87900,
                "v": 1000,
                "pct_change": -0.7,
            }
        ],
    )
    df = bonos()
    assert df.iloc[0]["ticker"] == "AL30"
    assert df.iloc[0]["ultimo"] == 87900


def test_bono_historico(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        bonos_mod,
        "get_json",
        lambda url, ttl=1800: [
            {"date": "2024-01-02", "o": 1, "h": 1, "l": 1, "c": 10, "v": 5},
            {"date": "2024-03-02", "o": 1, "h": 1, "l": 1, "c": 12, "v": 6},
        ],
    )
    df = bono_historico("AL30", desde="2024-03-01")
    assert len(df) == 1
    assert df.iloc[0]["cierre"] == 12


def test_ticker_vacio() -> None:
    with pytest.raises(ParametroInvalidoError):
        cedear("  ")
    with pytest.raises(ParametroInvalidoError):
        bono_historico("")
