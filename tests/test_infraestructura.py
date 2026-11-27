"""Tests de humo de la infraestructura: guardas, helpers y un recorrido sync y async."""

import os

import httpx
import keyring
import pytest

from unlam_mcp import parsers
from unlam_mcp.miel import MielClient, Settings

HTML_MATERIAS = """<div class="materia-bloque" data-id="123">
  <div class="materia-titulo">Materia de Prueba</div>
  <div>3600 - Com: 01-0001 - Alumno/a</div>
</div>"""


@pytest.mark.anyio
async def test_guarda_frena_requests_async_reales():
    # Puerto local que no responde: aunque la guarda fallara, no se sale a internet.
    async with httpx.AsyncClient() as cliente:
        with pytest.raises(RuntimeError, match="red"):
            await cliente.get("http://127.0.0.1:9/")


def test_guarda_frena_requests_sync_reales():
    with httpx.Client() as cliente, pytest.raises(RuntimeError, match="red"):
        cliente.get("http://127.0.0.1:9/")


def test_no_hay_variables_miel_en_el_entorno():
    assert not [k for k in os.environ if k.upper().startswith("MIEL_")]


def test_settings_no_lee_el_keyring(monkeypatch):
    # Gestor de credenciales falso: el test nunca puede llegar a leer el real.
    monkeypatch.setattr(keyring, "get_password", lambda *_: "valor-del-keyring")
    s = Settings(_env_file=None)
    assert s.usuario == ""
    assert s.clave.get_secret_value() == ""


def test_settings_no_lee_el_archivo_env(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "MIEL_USUARIO=usuario-del-env\nMIEL_CLAVE=clave-del-env\n", encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)
    s = Settings()
    assert s.usuario == ""
    assert s.clave.get_secret_value() == ""


def test_leer_fixture_lee_utf8(leer_fixture):
    assert "anonimización" in leer_fixture("README.md")


def test_parse_materias_con_html_minimo():
    [m] = parsers.parse_materias(HTML_MATERIAS)
    assert (m.id, m.nombre, m.codigo, m.comision, m.rol, m.oculta) == (
        "123", "Materia de Prueba", "3600", "01-0001", "Alumno/a", False)


@pytest.mark.anyio
async def test_miel_client_con_transporte_falso(transporte_falso, settings_falsas):
    transporte = transporte_falso({
        "/principal/home/": "",
        "/principal/event/login/": "",
        "/principal/event/isLogged/": "1",
        "/principal/interno/": HTML_MATERIAS,
    })
    async with MielClient(settings_falsas, transport=transporte) as miel:
        [m] = await miel.materias()
    assert m.nombre == "Materia de Prueba"


@pytest.mark.anyio
async def test_ruta_no_simulada_falla_con_mensaje_claro(transporte_falso):
    transporte = transporte_falso({})
    async with httpx.AsyncClient(transport=transporte, base_url="https://x.test") as cliente:
        with pytest.raises(AssertionError, match="Ruta no simulada: GET /nada"):
            await cliente.get("/nada")
