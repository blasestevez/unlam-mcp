"""Un test por `parse_*`, sobre páginas reales de MIeL anonimizadas (`fixtures/miel/`).

Los valores esperados están leídos del HTML de cada fixture, no de la salida del parser.
"""

from collections import Counter
from datetime import date, datetime, timedelta, timezone

import pytest

from unlam_mcp import parsers

ARGENTINA = timezone(timedelta(hours=-3))
SIN_RESPUESTAS = "https://github.com/blasestevez/unlam-mcp/issues/4"
ICONOS_EN_TEXTOS = "https://github.com/blasestevez/unlam-mcp/issues/5"


def test_parse_materias(leer_fixture):
    materias = parsers.parse_materias(leer_fixture("miel/materias.html"))

    assert len(materias) == 6
    oculta, activa = materias[0], materias[1]
    assert (oculta.id, oculta.nombre, oculta.codigo, oculta.comision, oculta.rol) == (
        "99000001", "Tutorías-DIIT", "TUTO_DIIT", "2025-TECWEB", "Alumno/a")  # fmt: skip
    assert oculta.oculta is True
    assert (activa.id, activa.nombre, activa.codigo, activa.comision, activa.oculta) == (
        "990002", "Base de Datos II", "2632", "01-4900", False)  # fmt: skip
    assert len(oculta.herramientas) == 5
    mensajes = oculta.herramientas[2]
    assert (mensajes.nombre, mensajes.pendientes) == ("Mensajes", 1)


def test_parse_contenidos(leer_fixture):
    contenidos = parsers.parse_contenidos(leer_fixture("miel/contenidos.html"))

    assert len(contenidos) == 64
    archivo = contenidos[2]
    assert (archivo.id, archivo.nombre, archivo.tipo, archivo.modulo, archivo.fecha_subida) == (
        "500003", "Teoria - Título de ejemplo 03", "archivo", "CONTENIDOS", date(2026, 4, 14))  # fmt: skip
    [enlace] = [c for c in contenidos if c.tipo == "enlace"]
    assert (enlace.id, enlace.nombre, enlace.modulo, enlace.fecha_subida) == (
        "500025", "TP - Título de ejemplo 25", "CONTENIDOS", date(2026, 4, 14))  # fmt: skip
    assert enlace.url == (
        "https://example.sharepoint.com/:u:/s/SitioDeEjemplo/EnlaceDeEjemplo?e=abc123"
    )


def test_parse_calendario(leer_fixture):
    eventos = parsers.parse_calendario(leer_fixture("miel/calendario.html"))

    assert len(eventos) == 12
    proximo, pasado = eventos[0], eventos[1]
    assert (proximo.fecha, proximo.materia, proximo.nombre, proximo.proximo) == (
        date(2026, 12, 4),
        "Tecnologia de Redes",
        "Actividad de ejemplo uno - Publicación de devolución",
        True,
    )
    assert (pasado.fecha, pasado.materia, pasado.nombre, pasado.proximo) == (
        date(2026, 11, 24), "Programacion Web III", "Evento Ejemplo", False)  # fmt: skip


def test_parse_practicas(leer_fixture):
    practicas = parsers.parse_practicas(leer_fixture("miel/practicas.html"))

    assert len(practicas) == 16  # sin el encabezado ni la fila genérica de id 0
    entregada = practicas[2]
    assert (entregada.id, entregada.nombre) == ("48882", "TP - Trabajo de ejemplo 03")
    assert (entregada.vencimiento, entregada.estado, entregada.nota) == (None, "ENTREGADO", None)


def test_parse_turnos(leer_fixture):
    turnos = parsers.parse_turnos(leer_fixture("miel/turnos.html"))

    assert len(turnos) == 2
    turno = turnos[0]
    assert (turno.id, turno.evento) == (
        None,  # el botón está deshabilitado y no trae id de horario
        "00 35 - Turnos de Recuperatorios (Parciales y Trabajos Practicos)",
    )
    assert (turno.fecha, turno.horario, turno.vacantes) == (date(2026, 11, 20), "1800-1840", 6)
    assert (turno.reservado, turno.disponible) == (False, False)


def test_parse_evaluaciones(leer_fixture):
    evaluaciones = parsers.parse_evaluaciones(leer_fixture("miel/evaluaciones.html"))

    assert len(evaluaciones) == 2
    e = evaluaciones[0]
    assert (e.id, e.titulo, e.tipo, e.estado) == (
        "99001", "2026-2C-Rec 2doParcial", "PDC", "Cerrado")  # fmt: skip


def test_parse_temas(leer_fixture):
    temas = parsers.parse_temas(leer_fixture("miel/temas.html"))

    assert len(temas) == 5
    t = temas[0]
    assert (t.id, t.titulo, t.mensajes, t.sin_leer, t.estado) == (
        "990101", "Título de ejemplo número uno del foro", 194, 0, "vencido")  # fmt: skip


@pytest.mark.xfail(reason=ICONOS_EN_TEXTOS, strict=True)
def test_parse_temas_descripcion_sin_nombre_de_icono(leer_fixture):
    tema = parsers.parse_temas(leer_fixture("miel/temas.html"))[1]

    assert tema.descripcion == "Tema público - Descripción de ejemplo del segundo tema."


def test_parse_mensajes(leer_fixture):
    mensajes = parsers.parse_mensajes(leer_fixture("miel/mensajes.html"))

    iniciales = [m for m in mensajes if m.responde_a is None]
    assert len(iniciales) == 3  # los que abren cada hilo
    m = iniciales[0]
    assert (m.id, m.autor, m.rol) == ("99000001", "Alumno Uno", "Alumno/a (com 11)")
    assert m.enviado == datetime(2024, 7, 1, 9, 15, tzinfo=ARGENTINA)
    assert m.texto.startswith("pruebas automáticas.")


@pytest.mark.xfail(reason=SIN_RESPUESTAS, strict=True)
def test_parse_mensajes_incluye_respuestas(leer_fixture):
    mensajes = parsers.parse_mensajes(leer_fixture("miel/mensajes.html"))

    assert len(mensajes) == 7  # 3 mensajes iniciales y 4 respuestas
    respuesta = next(m for m in mensajes if m.id == "99000002")
    assert (respuesta.responde_a, respuesta.autor) == ("99000001", "Alumno Dos")


def test_parse_bandeja(leer_fixture):
    mensajes, hay_mas = parsers.parse_bandeja(leer_fixture("miel/bandeja.html"))

    assert len(mensajes) == 25
    assert hay_mas is True
    primero, segundo = mensajes[0], mensajes[1]
    assert (primero.id, primero.fecha, primero.remitente, primero.asunto) == (
        "99100025", date(2024, 5, 1), "Docente Uno", "Devolución")  # fmt: skip
    assert (primero.leido, primero.tiene_adjunto) == (True, True)
    assert (segundo.id, segundo.remitente, segundo.asunto, segundo.tiene_adjunto) == (
        "99100024", "Alumno Uno", "RE: ej", False)  # fmt: skip


def test_parse_mensaje(leer_fixture):
    m = parsers.parse_mensaje(leer_fixture("miel/mensaje.html"), "990501")

    assert (m.id, m.asunto, m.de) == ("990501", "Información / ejemplo", "DOCENTE, UNO")
    assert m.enviado == datetime(2025, 9, 23, 14, 7, 41, tzinfo=ARGENTINA)
    assert [a.nombre for a in m.adjuntos] == ["Archivo_Ejemplo.png"]


@pytest.mark.xfail(reason=ICONOS_EN_TEXTOS, strict=True)
def test_parse_mensaje_para_sin_nombre_de_icono(leer_fixture):
    m = parsers.parse_mensaje(leer_fixture("miel/mensaje.html"), "990501")

    assert m.para == "3 personas"


def test_parse_enviados(leer_fixture):
    enviados = parsers.parse_enviados(leer_fixture("miel/enviados.html"))

    assert enviados == [("99500001", "Título de ejemplo")]


def test_parse_destinatarios(leer_fixture):
    destinatarios = parsers.parse_destinatarios(leer_fixture("miel/destinatarios.html"))

    assert Counter(d.tipo for d in destinatarios) == {"tutores": 1, "tutor": 1, "alumno": 4}
    d = destinatarios[4]
    assert (d.id, d.nombre, d.tipo) == ("990132", "ÑANDÚ DE EJEMPLO, ALUMNA TRES", "alumno")


def test_parse_grupos(leer_fixture):
    [grupo] = parsers.parse_grupos(leer_fixture("miel/grupos.html"))

    assert (grupo.id, grupo.nombre) == ("990101", "Grupo 01 - Proyecto Ejemplo")
    assert grupo.integrantes == [
        "PRUEBA MUESTRA, ALUMNO UNO",
        "ÑANDÚ FICTICIO, ALUMNA DOS",
        "EJEMPLO, ÁLVARO TRES",
    ]


def test_parse_asistencia(leer_fixture):
    asistencias, notas = parsers.parse_asistencia(leer_fixture("miel/asistencia.html"))

    assert (len(asistencias), len(notas)) == (3, 3)
    clase = asistencias[1]
    assert (clase.fecha, clase.estado) == (date(2024, 9, 19), "Ausente")
    nota = notas[0]
    assert (nota.titulo, nota.resultado) == (
        "2024-2C-Autoevaluación de ejemplo 1",
        "DESAPROBADO Correctas: 7 / 20 Porcentaje: 35%",
    )
