"""Frena datos personales en `tests/fixtures/` antes de que lleguen al repo público.

Busca patrones conocidos sobre el texto crudo (tags y atributos incluidos). No reemplaza la
revisión manual: un nombre o el texto de un mensaje no se detectan solos.
"""

import html
import re
from pathlib import Path
from urllib.parse import unquote

import pytest

from unlam_mcp import parsers

CARPETA_FIXTURES = Path(__file__).parent / "fixtures"
FIXTURES = sorted(r for r in CARPETA_FIXTURES.rglob("*") if r.suffix in (".html", ".json"))

_MAIL = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
# 7 u 8 dígitos aislados, con o sin puntos. Detrás de / o = es un ID de URL, no un DNI.
# Detrás de _ o - sí se busca: los archivos subidos suelen llamarse "TP1_Apellido_<DNI>".
_DNI = re.compile(r"(?<![\d/=])(?<!\d\.)\d{1,2}\.?\d{3}\.?\d{3}(?!\.?\d)")
# Excepción a lo anterior: en las descargas, MIeL pone "\_<número>" dentro de la URL.
_DNI_EN_DESCARGA = re.compile(r"(?:%5C|\\)_(\d{7,8})(?!\d)", re.IGNORECASE)
# Y los avatares subidos por personas pueden tener el DNI como nombre de archivo.
_RUTA_AVATAR = re.compile(r"avatares/([^\"'?\s)]+)", re.IGNORECASE)
_FORMULARIO = re.compile(r"__VIEWSTATE|__EVENTVALIDATION|csrf", re.IGNORECASE)
# Cadenas largas que mezclan letras y al menos 5 números (con - o _ en el medio, como los
# JWT): sesiones, hashes, imágenes en base64. Con menos dígitos suele ser un nombre de archivo.
_TOKEN = re.compile(
    r"(?<![\w-])(?=(?:[a-z_-]*\d){5})(?=[\d_-]*[a-z])[a-z0-9_-]{26,}(?![\w-])", re.IGNORECASE
)


def _es_dni_ficticio(numero: str) -> bool:
    # Los ficticios tienen 8 dígitos y empiezan con 99; con 7 dígitos, 99xxxxx es un DNI real.
    digitos = numero.replace(".", "")
    return len(digitos) == 8 and digitos.startswith("99")


def buscar_datos_sensibles(texto: str) -> list[str]:
    """Devuelve las coincidencias sospechosas; una lista vacía significa limpio."""
    # Decodifica "%40" y "&#64;" para que un mail o número escrito así no se escape.
    texto = html.unescape(unquote(texto))
    mails = [m[0] for m in _MAIL.finditer(texto) if m[1].lower() != "example.com"]
    numeros = _DNI.findall(texto) + _DNI_EN_DESCARGA.findall(texto)
    for ruta in _RUTA_AVATAR.findall(texto):
        numeros += re.findall(r"(?<!\d)\d{7,8}(?!\d)", ruta)
    dnis = [d for d in numeros if not _es_dni_ficticio(d)]
    return mails + dnis + _FORMULARIO.findall(texto) + _TOKEN.findall(texto)


@pytest.mark.parametrize("ruta", FIXTURES, ids=lambda r: r.name)
def test_fixture_sin_datos_personales(ruta):
    assert buscar_datos_sensibles(ruta.read_text(encoding="utf-8")) == []


def test_hay_un_fixture_por_parser():
    nombres = {f.stem for f in (CARPETA_FIXTURES / "miel").glob("*.html")}
    esperados = {n.removeprefix("parse_") for n in dir(parsers) if n.startswith("parse_")}
    assert esperados <= nombres


def test_detecta_mail_real():
    assert buscar_datos_sensibles('<a href="mailto:Persona.Real@UNLAM.edu.ar">x</a>')


def test_acepta_mail_de_example():
    assert buscar_datos_sensibles("alumno.uno@example.com") == []


def test_detecta_dni_con_y_sin_puntos():
    assert buscar_datos_sensibles("DNI 12345678")
    assert buscar_datos_sensibles("DNI 12.345.678")


def test_acepta_dni_ficticio():
    assert buscar_datos_sensibles("DNI 99123456") == []


def test_acepta_ids_dentro_de_urls():
    assert buscar_datos_sensibles('<a href="/contenido/archivos/comision/12345678">') == []


def test_detecta_dni_en_url_de_descarga():
    # MIeL antepone códigos al nombre del archivo, separados por barra invertida y "_".
    assert buscar_datos_sensibles('<a href="/x/a/2634%5C_12345678%5C_out%5C_tp.pdf/t/P">')
    assert buscar_datos_sensibles(r"/x/a/2634\_12345678\_out\_tp.pdf")
    assert buscar_datos_sensibles('<a href="/x/a/2634%5C_99123456%5C_out%5C_tp.pdf">') == []


def test_detecta_dni_en_nombre_de_avatar():
    assert buscar_datos_sensibles('url("https://x/data2/avatares/12345678.jpg?0")')
    assert buscar_datos_sensibles('<img src="/data2/avatares/thumbs/avatar_1234567.png">')
    assert buscar_datos_sensibles('<img src="/data2/avatares/99123456.jpg?0">') == []


def test_detecta_tokens_de_formulario():
    assert buscar_datos_sensibles('<input type="hidden" name="__VIEWSTATE" value="abc">')
    assert buscar_datos_sensibles('<meta name="csrf-token" content="abc">')


def test_detecta_tokens_largos():
    assert buscar_datos_sensibles('<input value="9f8a7b6c5d4e3f2a1b0c9d8e7f6a5b4c">')


def test_detecta_mail_codificado():
    assert buscar_datos_sensibles('<a href="mailto:persona.real%40unlam.edu.ar">x</a>')
    assert buscar_datos_sensibles("persona.real&#64;unlam.edu.ar")


def test_detecta_dni_en_nombre_de_archivo():
    assert buscar_datos_sensibles('<a title="TP1_Perez_30123456.pdf">TP1</a>')
    assert buscar_datos_sensibles("<span>TP1-Perez-30123456.docx</span>")


def test_detecta_dni_de_siete_digitos_que_empieza_con_99():
    assert buscar_datos_sensibles("DNI 9912345")
    assert buscar_datos_sensibles("DNI 9.912.345")


def test_detecta_tokens_con_guiones():
    assert buscar_datos_sensibles('<input value="a1B2-c3D4_e5F6-g7H8_i9J0-k1L2">')


def test_acepta_urls_y_palabras_largas():
    texto = '<a href="/mensajeria/verEntrada/comision/1234/pag/1/from/entrada/id/5678">'
    assert buscar_datos_sensibles(texto + "Otorrinolaringologicamente</a>") == []
