"""Fixtures compartidas. Los tests no tocan la red ni leen credenciales reales."""

import os

import httpx
import pytest

from unlam_mcp.miel import Settings


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    """Hace fallar cualquier request real de httpx. `MockTransport` no se ve afectado."""

    def frenar(request: httpx.Request):
        raise RuntimeError(f"Un test intentó salir a la red: {request.method} {request.url}")

    async def frenar_async(self, request):
        frenar(request)

    def frenar_sync(self, request):
        frenar(request)

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", frenar_async)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", frenar_sync)


@pytest.fixture(autouse=True)
def sin_credenciales_reales(monkeypatch):
    """`Settings` no puede levantar credenciales del entorno, del `.env` ni del keyring."""
    for nombre in list(os.environ):
        if nombre.upper().startswith("MIEL_"):
            monkeypatch.delenv(nombre)
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setattr("unlam_mcp.miel.leer_credenciales", lambda: None)
