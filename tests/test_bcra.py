from __future__ import annotations

import pytest

from argendata import bcra
from argendata.exceptions import FuenteError, ParametroInvalidoError


def test_reservas_pagina_y_ordena(monkeypatch: pytest.MonkeyPatch) -> None:
    llamadas: list[dict] = []

    def fake(url: str, params=None, ttl: float = 900):
        llamadas.append(params or {})
        offset = int((params or {}).get("offset") or 0)
        if offset == 0:
            detalle = [
                {"fecha": "2024-01-03", "valor": 2},
                {"fecha": "2024-01-02", "valor": 1},
            ]
        else:
            detalle = [{"fecha": "2024-01-01", "valor": 0.5}]
        return {
            "status": 200,
            "metadata": {"resultset": {"count": 3, "offset": offset, "limit": 3000}},
            "results": [{"idVariable": 1, "detalle": detalle}],
        }

    monkeypatch.setattr("argendata.bcra.get_json", fake)
    df = bcra.reservas(desde="2024-01-01", hasta="2024-01-03")
    assert df["valor"].tolist() == [0.5, 1.0, 2.0]
    assert df["variable"].iloc[0] == "reservas"
    assert llamadas[0]["desde"] == "2024-01-01"


def test_variable_desconocida() -> None:
    with pytest.raises(ParametroInvalidoError, match="desconocida"):
        bcra.serie("pbi")


def test_bcra_sin_results(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "argendata.bcra.get_json",
        lambda url, params=None, ttl=900: {"status": 200},
    )
    with pytest.raises(FuenteError, match="results"):
        bcra.base_monetaria(desde="2024-01-01", hasta="2024-01-02")


def test_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        "status": 200,
        "metadata": {"resultset": {"count": 1, "offset": 0, "limit": 1000}},
        "results": [
            {
                "idVariable": 1,
                "descripcion": "Reservas internacionales",
                "categoria": "Principales Variables",
                "tipoSerie": "Saldos",
                "periodicidad": "D",
                "unidadExpresion": "En millones de USD",
                "moneda": "ME",
                "primerFechaInformada": "1996-01-03",
                "ultFechaInformada": "2026-12-23",
                "ultValorInformado": 52676,
            }
        ],
    }
    monkeypatch.setattr("argendata.bcra.get_json", lambda url, params=None, ttl=3600: payload)
    df = bcra.variables()
    assert df.iloc[0]["id"] == 1
    assert df.iloc[0]["ultimo_valor"] == 52676
