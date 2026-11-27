# Fixtures de tests

Páginas y respuestas de ejemplo que usan los tests. No pueden contener datos personales reales.

## Reglas de anonimización

- La misma persona se reemplaza siempre por el mismo alias dentro de un fixture
  ("Alumno Uno", "Docente Dos").
- DNI y legajos ficticios, con formato válido.
- Mails con dominio `@example.com`.
- Los textos libres (mensajes, foros, nombres de archivos subidos) se cambian por texto
  neutro, sin tocar la estructura HTML.
- Las notas y la asistencia se reemplazan por valores inventados.
- Se cambian los IDs que permitan identificar a alguien.

Todo fixture se revisa a mano antes de commitearlo.
