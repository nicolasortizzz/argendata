"""Cliente HTTP compartido: timeouts, User-Agent, caché y errores claros."""

from __future__ import annotations

import json
from typing import Any

import requests

from argendata._cache import CACHE
from argendata.exceptions import FuenteError

__version_ua__ = "0.1.0"
USER_AGENT = (
    f"argendata/{__version_ua__} "
    "(+https://github.com/nicolasortizzz/argendata; python-library)"
)

_timeout: float = 20.0
_session: requests.Session | None = None


def get_timeout() -> float:
    return _timeout


def set_timeout(seconds: float) -> None:
    """Cambia el timeout HTTP global, en segundos."""
    global _timeout
    if seconds <= 0:
        raise ValueError("El timeout tiene que ser mayor a 0 segundos.")
    _timeout = float(seconds)


def clear_cache() -> None:
    """Vacía la caché en memoria."""
    CACHE.clear()


def set_cache_enabled(enabled: bool) -> None:
    """Activa o desactiva la caché en memoria."""
    CACHE.enabled = bool(enabled)


def _get_session() -> requests.Session:
    global _session
    if _session is None:
        session = requests.Session()
        session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/csv, text/plain, */*",
            }
        )
        _session = session
    return _session


def get_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    ttl: float = 60.0,
    timeout: float | None = None,
) -> Any:
    """GET JSON con caché. Lanza FuenteError si la respuesta no sirve."""
    cache_key = _cache_key("json", url, params)
    cached = CACHE.get(cache_key)
    if cached is not None:
        return cached

    response = _request(url, params=params, timeout=timeout)
    try:
        payload = response.json()
    except json.JSONDecodeError as exc:
        raise FuenteError(
            f"La fuente no devolvió JSON válido ({url}).",
            url=url,
            status_code=response.status_code,
        ) from exc

    CACHE.set(cache_key, payload, ttl)
    return payload


def get_text(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    ttl: float = 60.0,
    timeout: float | None = None,
) -> str:
    """GET de texto (CSV u otro) con caché."""
    cache_key = _cache_key("text", url, params)
    cached = CACHE.get(cache_key)
    if cached is not None:
        return cached

    response = _request(url, params=params, timeout=timeout)
    text = response.text
    CACHE.set(cache_key, text, ttl)
    return text


def _request(
    url: str,
    *,
    params: dict[str, Any] | None,
    timeout: float | None,
) -> requests.Response:
    wait = _timeout if timeout is None else timeout
    try:
        response = _get_session().get(url, params=params, timeout=wait)
    except requests.Timeout as exc:
        raise FuenteError(
            f"Timeout de {wait:.0f}s al consultar {url}.",
            url=url,
        ) from exc
    except requests.RequestException as exc:
        raise FuenteError(
            f"No se pudo conectar con {url}: {exc}",
            url=url,
        ) from exc

    if response.status_code >= 400:
        snippet = (response.text or "").strip().replace("\n", " ")[:180]
        detail = f" HTTP {response.status_code}."
        if snippet:
            detail += f" Respuesta: {snippet}"
        raise FuenteError(
            f"La fuente respondió con error al consultar {url}.{detail}",
            url=url,
            status_code=response.status_code,
        )
    return response


def _cache_key(kind: str, url: str, params: dict[str, Any] | None) -> str:
    if not params:
        return f"{kind}:{url}"
    encoded = "&".join(f"{k}={params[k]}" for k in sorted(params))
    return f"{kind}:{url}?{encoded}"
