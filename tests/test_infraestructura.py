"""Tests de humo de la infraestructura: guardas de red y credenciales."""

import os

import httpx
import keyring
import pytest

from unlam_mcp.miel import Settings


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
