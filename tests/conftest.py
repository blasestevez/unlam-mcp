"""Fixtures compartidas. Los tests no tocan la red ni leen credenciales reales."""

import os
from pathlib import Path

import httpx
import pytest

from unlam_mcp.miel import Settings

CARPETA_FIXTURES = Path(__file__).parent / "fixtures"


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


@pytest.fixture
def leer_fixture():
    """`leer_fixture("miel/materias.html")` devuelve el texto de ese archivo en `fixtures/`."""

    def leer(ruta: str) -> str:
        # UTF-8 explícito: en Windows el locale por defecto rompe las tildes.
        return (CARPETA_FIXTURES / ruta).read_text(encoding="utf-8")

    return leer


@pytest.fixture
def transporte_falso():
    """Arma un `MockTransport` a partir de `{ruta: texto o httpx.Response}`."""

    def armar(rutas: dict[str, str | httpx.Response]) -> httpx.MockTransport:
        def responder(request: httpx.Request) -> httpx.Response:
            ruta = request.url.path
            if ruta not in rutas:
                raise AssertionError(f"Ruta no simulada: {request.method} {ruta}")
            respuesta = rutas[ruta]
            if isinstance(respuesta, str):
                return httpx.Response(200, text=respuesta)
            return respuesta

        return httpx.MockTransport(responder)

    return armar


@pytest.fixture
def settings_falsas(tmp_path) -> Settings:
    return Settings(
        _env_file=None,
        usuario="alumno.uno",
        clave="clave-falsa",
        intervalo_minimo=0,
        carpeta=tmp_path,
        base_url="https://miel.unlam.edu.ar",
    )
