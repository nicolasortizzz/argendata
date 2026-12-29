"""Fixtures compartidas: cada test arranca con caché limpia."""

from __future__ import annotations

import pytest

from argendata._http import clear_cache, set_cache_enabled


@pytest.fixture(autouse=True)
def _cache_limpia() -> None:
    set_cache_enabled(True)
    clear_cache()
    yield
    clear_cache()
