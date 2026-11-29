"""Tests de humo de la infraestructura: guardas, helpers y un recorrido sync y async."""

import os
from pathlib import Path

import httpx
import keyring
import pytest

from unlam_mcp import parsers
from unlam_mcp.miel import (
    SERVICIO_KEYRING,
    MielClient,
    Settings,
    borrar_credenciales,
    guardar_credenciales,
)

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


def test_solo_queda_miel_carpeta_en_el_entorno():
    assert [k for k in os.environ if k.upper().startswith("MIEL_")] == ["MIEL_CARPETA"]


def test_carpeta_viene_de_miel_carpeta_temporal(tmp_path):
    assert Settings(_env_file=None).carpeta == (tmp_path / "MIeL").resolve()


def test_carpeta_por_defecto_cae_en_el_home_temporal(monkeypatch, tmp_path):
    monkeypatch.delenv("MIEL_CARPETA")
    assert Settings(_env_file=None).carpeta == Path.home() / "MIeL"
    assert Path.home().name.startswith("home")
    assert not Path.home().is_relative_to(tmp_path)


def test_carpeta_vacia_cae_en_el_home_temporal():
    assert Settings(_env_file=None, carpeta="").carpeta == Path.home() / "MIeL"


def test_tmp_path_del_test_queda_vacio(tmp_path):
    assert list(tmp_path.iterdir()) == []


def test_guardar_y_borrar_credenciales_usan_keyring_en_memoria(sin_credenciales_reales):
    guardar_credenciales("alumno.uno", "clave-falsa")
    assert sin_credenciales_reales.guardadas[(SERVICIO_KEYRING, "alumno.uno")] == "clave-falsa"
    assert borrar_credenciales() is True
    assert sin_credenciales_reales.guardadas == {}


def test_todo_camino_al_keyring_usa_el_backend_en_memoria(sin_credenciales_reales):
    from keyring import set_password

    assert keyring.get_keyring() is sin_credenciales_reales
    set_password("servicio", "alumno.uno", "x")
    keyring.get_keyring().set_password("servicio", "alumno.dos", "y")
    assert keyring.get_credential("servicio", "alumno.uno").password == "x"
    assert sin_credenciales_reales.guardadas == {
        ("servicio", "alumno.uno"): "x", ("servicio", "alumno.dos"): "y"}


def test_settings_sin_credenciales_guardadas_queda_vacio():
    s = Settings(_env_file=None)
    assert s.usuario == ""
    assert s.clave.get_secret_value() == ""


def test_settings_lee_las_credenciales_guardadas():
    guardar_credenciales("alumno.uno", "clave-falsa")
    s = Settings(_env_file=None)
    assert s.usuario == "alumno.uno"
    assert s.clave.get_secret_value() == "clave-falsa"


def test_settings_no_lee_el_archivo_env(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text(
        "MIEL_USUARIO=usuario-del-env\nMIEL_CLAVE=clave-del-env\n", encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)
    s = Settings()
    assert s.usuario == ""
    assert s.clave.get_secret_value() == ""


def test_leer_fixture_lee_utf8(leer_fixture):
    assert leer_fixture("utf8.txt").strip() == "Ñandú: anonimización, educación y años"


def test_parse_materias_con_html_minimo():
    [m] = parsers.parse_materias(HTML_MATERIAS)
    assert (m.id, m.nombre, m.codigo, m.comision, m.rol, m.oculta) == (
        "123", "Materia de Prueba", "3600", "01-0001", "Alumno/a", False)


@pytest.mark.anyio
async def test_miel_client_con_transporte_falso(transporte_falso, settings_falsas):
    transporte = transporte_falso({
        "/principal/home/": "",
        "POST /principal/event/login/": "",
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
        with pytest.raises(AssertionError, match="Host no simulado: x.test"):
            await cliente.get("/nada")
    transporte = transporte_falso({}, host="x.test")
    async with httpx.AsyncClient(transport=transporte, base_url="https://x.test") as cliente:
        with pytest.raises(AssertionError, match="Ruta no simulada: GET /nada"):
            await cliente.get("/nada")


@pytest.mark.anyio
async def test_clave_con_metodo_no_acepta_otro_metodo(transporte_falso):
    transporte = transporte_falso({"POST /login/": "ok"})
    async with httpx.AsyncClient(
        transport=transporte, base_url="https://miel.unlam.edu.ar"
    ) as cliente:
        respuesta = await cliente.post("/login/")
        assert respuesta.text == "ok"
        assert respuesta.headers["content-type"].startswith("text/html")

        with pytest.raises(AssertionError, match="Ruta no simulada: GET /login/"):
            await cliente.get("/login/")


@pytest.mark.anyio
async def test_respuesta_fija_se_copia_en_cada_request(transporte_falso):
    transporte = transporte_falso({"/a": httpx.Response(404), "/b": httpx.Response(404)})
    async with httpx.AsyncClient(
        transport=transporte, base_url="https://miel.unlam.edu.ar"
    ) as cliente:
        a = await cliente.get("/a")
        b = await cliente.get("/b")
        otra_a = await cliente.get("/a")
    assert a is not otra_a
    assert (a.status_code, a.request.url.path, b.request.url.path) == (404, "/a", "/b")


def test_keyring_en_memoria_se_declara_no_viable(sin_credenciales_reales):
    # Solo se mira esta clase: evaluar `viable` en los demás backends abriría D-Bus en Linux.
    assert type(sin_credenciales_reales).viable is False
