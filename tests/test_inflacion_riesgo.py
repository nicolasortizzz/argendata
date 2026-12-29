from __future__ import annotations

import pytest

import importlib

from argendata import inflacion, ipc, riesgo_pais, riesgo_pais_actual

inflacion_mod = importlib.import_module("argendata.inflacion")
riesgo_mod = importlib.import_module("argendata.riesgo")
from argendata.exceptions import ParametroInvalidoError


def test_inflacion_ambas(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake(url: str, ttl: float = 3600, timeout=None):
        if url.endswith("inflacion"):
            return [
                {"fecha": "2024-01-31", "valor": 20.6},
                {"fecha": "2024-02-29", "valor": 13.2},
            ]
        if url.endswith("inflacionInteranual"):
            return [
                {"fecha": "2024-01-31", "valor": 254.2},
                {"fecha": "2024-02-29", "valor": 276.2},
            ]
        raise AssertionError(url)

    monkeypatch.setattr(inflacion_mod, "get_json", fake)
    df = inflacion(desde="2024-02-01")
    assert list(df.columns) == ["fecha", "mensual", "fuente", "interanual"]
    assert len(df) == 1
    assert df.iloc[0]["mensual"] == 13.2
    assert df.iloc[0]["interanual"] == 276.2


def test_inflacion_tipo_invalido() -> None:
    with pytest.raises(ParametroInvalidoError):
        inflacion(tipo="semanal")


def test_ipc_filtra_nacional(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = [
        {
            "periodo": "2024-01",
            "regionId": "nacional",
            "aperturaId": "ipc-0",
            "indice": 100,
            "vm": 20.6,
            "via": 254.2,
            "vacum": 20.6,
        },
        {
            "periodo": "2024-01",
            "regionId": "gba",
            "aperturaId": "ipc-0",
            "indice": 99,
            "vm": 19.0,
            "via": 200.0,
            "vacum": 19.0,
        },
    ]
    monkeypatch.setattr(
        inflacion_mod,
        "get_json",
        lambda url, ttl=86400, timeout=40: payload,
    )
    df = ipc()
    assert len(df) == 1
    assert df.iloc[0]["region"] == "nacional"
    assert df.iloc[0]["mensual"] == 20.6


def test_riesgo_pais(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        riesgo_mod,
        "get_json",
        lambda url, ttl=1800: [
            {"fecha": "2024-01-02", "valor": 1900},
            {"fecha": "2024-06-03", "valor": 1500},
        ],
    )
    df = riesgo_pais(desde="2024-06-01")
    assert len(df) == 1
    assert df.iloc[0]["valor"] == 1500


def test_riesgo_actual(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        riesgo_mod,
        "get_json",
        lambda url, ttl=120: {
            "valor": 794,
            "fecha": "2026-12-28",
            "variacionPorcentual": 0.38,
            "fechaActualizacion": "2026-12-29T02:53:20.123Z",
        },
    )
    df = riesgo_pais_actual()
    assert df.iloc[0]["valor"] == 794
