from __future__ import annotations

import pandas as pd
import pytest
import requests

from argendata._http import clear_cache, get_json, set_cache_enabled, set_timeout
from argendata.cli import main
from argendata.exceptions import FuenteError, ParametroInvalidoError
from argendata._util import parse_fecha


class _FakeResponse:
    def __init__(self, payload=None, status_code=200, text="", json_error=False):
        self._payload = payload
        self.status_code = status_code
        self.text = text
        self._json_error = json_error

    def json(self):
        if self._json_error:
            raise ValueError("no json")
        return self._payload


def test_get_json_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"n": 0}

    class Session:
        headers = {}

        def get(self, url, params=None, timeout=None):
            calls["n"] += 1
            return _FakeResponse({"ok": True}, text='{"ok": true}')

    monkeypatch.setattr("argendata._http._get_session", lambda: Session())
    set_cache_enabled(True)
    clear_cache()
    assert get_json("https://example.test/x", ttl=60) == {"ok": True}
    assert get_json("https://example.test/x", ttl=60) == {"ok": True}
    assert calls["n"] == 1


def test_get_json_http_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class Session:
        headers = {}

        def get(self, url, params=None, timeout=None):
            return _FakeResponse(status_code=503, text="unavailable")

    monkeypatch.setattr("argendata._http._get_session", lambda: Session())
    clear_cache()
    with pytest.raises(FuenteError, match="503"):
        get_json("https://example.test/fail", ttl=0)


def test_get_json_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    class Session:
        headers = {}

        def get(self, url, params=None, timeout=None):
            raise requests.Timeout("slow")

    monkeypatch.setattr("argendata._http._get_session", lambda: Session())
    with pytest.raises(FuenteError, match="Timeout"):
        get_json("https://example.test/slow", ttl=0)


def test_timeout_invalido() -> None:
    with pytest.raises(ValueError):
        set_timeout(0)
    set_timeout(20)


def test_parse_fecha() -> None:
    assert str(parse_fecha("2024-01-31", nombre="desde")) == "2024-01-31"
    with pytest.raises(ParametroInvalidoError):
        parse_fecha("31-31-2024", nombre="desde")


def test_cli_dolar(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    df = pd.DataFrame(
        [{"casa": "mep", "nombre": "MEP", "compra": 1, "venta": 2, "fecha": "hoy", "fuente": "x"}]
    )
    monkeypatch.setattr("argendata.cli.dolar", lambda casa=None: df)
    assert main(["dolar", "mep"]) == 0
    out = capsys.readouterr().out
    assert "mep" in out
    assert "venta" in out


def test_cli_error(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    def boom(casa=None):
        raise FuenteError("fuente caída")

    monkeypatch.setattr("argendata.cli.dolar", boom)
    assert main(["dolar"]) == 1
    assert "fuente caída" in capsys.readouterr().err
