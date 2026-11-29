"""Fixtures compartidas. Los tests no tocan la red ni leen credenciales reales."""

import os
from pathlib import Path

import httpx
import keyring
import keyring.backend
import keyring.core
import keyring.errors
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


class KeyringEnMemoria(keyring.backend.KeyringBackend):
    """Gestor de credenciales falso: guarda todo en un diccionario.

    keyring registra cada subclase al definirla. `viable = False` la deja fuera de la
    detección automática: solo se usa vía `set_keyring`, que no mira `viable`.
    """

    priority = 1
    viable = False

    def __init__(self) -> None:
        super().__init__()
        self.guardadas: dict[tuple[str, str], str] = {}

    def get_password(self, service: str, username: str) -> str | None:
        return self.guardadas.get((service, username))

    def set_password(self, service: str, username: str, password: str) -> None:
        self.guardadas[(service, username)] = password

    def delete_password(self, service: str, username: str) -> None:
        if self.guardadas.pop((service, username), None) is None:
            raise keyring.errors.PasswordDeleteError(username)


@pytest.fixture(autouse=True)
def sin_credenciales_reales(monkeypatch, tmp_path, tmp_path_factory):
    """Aísla los tests del entorno, del `.env`, del keyring y de la carpeta personal.

    `HOME`/`USERPROFILE` apuntan a un directorio temporal propio (fuera del `tmp_path`
    del test, que queda vacío), así que también el valor por defecto de la carpeta
    (`~/MIeL`) cae ahí. El backend de keyring se reemplaza entero
    (no solo algunas funciones), así que ningún camino llega al gestor del sistema.
    Devuelve el backend en memoria (`.guardadas` tiene las credenciales).
    """
    for nombre in list(os.environ):
        if nombre.upper().startswith("MIEL_"):
            monkeypatch.delenv(nombre)
    casa = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(casa))
    monkeypatch.setenv("USERPROFILE", str(casa))
    monkeypatch.setenv("MIEL_CARPETA", str(tmp_path / "MIeL"))
    monkeypatch.setitem(Settings.model_config, "env_file", None)

    # Registrar el valor actual para que monkeypatch lo restaure al final, sin
    # llamar a get_keyring(), que dispararía la detección del gestor real.
    # `raising=False`: si keyring renombra el atributo privado, no se caen todos los tests.
    monkeypatch.setattr(
        keyring.core,
        "_keyring_backend",
        getattr(keyring.core, "_keyring_backend", None),
        raising=False,
    )
    memoria = KeyringEnMemoria()
    keyring.set_keyring(memoria)
    return memoria


@pytest.fixture
def leer_fixture():
    """`leer_fixture("miel/materias.html")` devuelve el texto de ese archivo en `fixtures/`."""

    def leer(ruta: str) -> str:
        # UTF-8 explícito: en Windows el locale por defecto rompe las tildes.
        return (CARPETA_FIXTURES / ruta).read_text(encoding="utf-8")

    return leer


@pytest.fixture
def transporte_falso():
    """Arma un `MockTransport` a partir de `{clave: texto o httpx.Response}`.

    La clave es `"METODO /ruta"` (solo ese método) o `"/ruta"` (cualquier método).
    La query string se ignora: `/archivo?id=5` se busca como `/archivo`.
    Intraconsulta todavía no se puede simular: ver https://github.com/blasestevez/unlam-mcp/issues/3.
    Un texto se responde como `text/html`, igual que MIeL (el cliente decide por ese header).
    Un request a otro host que `host` falla, igual que una ruta o método no simulados.
    """

    def armar(
        rutas: dict[str, str | httpx.Response], host: str = "miel.unlam.edu.ar"
    ) -> httpx.MockTransport:
        def responder(request: httpx.Request) -> httpx.Response:
            if request.url.host != host:
                raise AssertionError(f"Host no simulado: {request.url.host} (se esperaba {host})")
            ruta = request.url.path
            con_metodo = f"{request.method} {ruta}"
            clave = con_metodo if con_metodo in rutas else ruta
            if clave not in rutas:
                raise AssertionError(f"Ruta no simulada: {con_metodo}")
            respuesta = rutas[clave]
            if isinstance(respuesta, str):
                return httpx.Response(
                    200, text=respuesta, headers={"content-type": "text/html; charset=utf-8"}
                )
            # Copia nueva por request: httpx le pisa `.request` al objeto que devolvemos.
            # Solo sirve con respuestas ya leídas (`content=bytes`, no un iterador).
            return httpx.Response(
                respuesta.status_code, headers=respuesta.headers, content=respuesta.content
            )

        return httpx.MockTransport(responder)

    return armar


@pytest.fixture
def settings_falsas(tmp_path) -> Settings:
    return Settings(
        _env_file=None,
        usuario="alumno.uno",
        clave="clave-falsa",
        intervalo_minimo=0,
        carpeta=tmp_path / "MIeL",
        base_url="https://miel.unlam.edu.ar",
    )
