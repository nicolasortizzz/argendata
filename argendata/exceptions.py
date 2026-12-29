"""Excepciones públicas de argendata."""

from __future__ import annotations


class ArgendataError(Exception):
    """Error base de la librería."""


class FuenteError(ArgendataError):
    """La fuente pública no respondió o devolvió un payload inesperado."""

    def __init__(
        self,
        message: str,
        *,
        url: str | None = None,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.url = url
        self.status_code = status_code


class CasaDesconocidaError(ArgendataError, ValueError):
    """El nombre de casa de dólar no está soportado."""


class ParametroInvalidoError(ArgendataError, ValueError):
    """Un argumento de la API no es válido."""


class DependenciaOpcionalError(ArgendataError, ImportError):
    """Falta un extra opcional, por ejemplo yfinance."""
