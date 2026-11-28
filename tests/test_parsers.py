"""Un test por `parse_*`, sobre páginas reales de MIeL anonimizadas (`fixtures/miel/`).

Los valores esperados están leídos del HTML de cada fixture, no de la salida del parser.
"""

from datetime import date

from unlam_mcp import parsers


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
