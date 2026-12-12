# 16 · Las dos interfaces de la app y dónde se engancha cada uno

La app tiene **dos interfaces**, que se eligen arriba en la barra lateral:

| Interfaz | Para quién | Dónde está el código | Qué muestra |
|---|---|---|---|
| **Equipo clínico** | Neuróloga, enfermera gestora de casos, unidad | `app/app.py` (+ `app/ui.py`, `app/agenda.py`) | Menú arriba: Agenda (con «Tu unidad»), Pacientes (la ficha se abre al pulsar un paciente), Nueva visita |
| **Paciente** | La persona y su familia, **en la consulta** (D1) | `app/vista_paciente.py` | Cuatro pestañas: **Tu situación** (mensaje con el color del estado, cuándo hablarlo, números solo si los pide con pictograma (D3), próxima cita con mini calendario y lista de visitas, a quién llamar y cuándo es del 112) · **La gastrostomía** (qué es y el proceso paso a paso; con sonda: **Tu sonda**, sus cuidados) · **Preparar la visita** (preguntas, «qué es importante para ti», cómo te sientes, notas propias, qué observar) · **Para la familia** (texto, recursos y hoja para casa en HTML imprimible). Botón **Escuchar** con la voz del navegador |

Desde la ficha, el botón **«Vista del paciente»** abre la misma persona en la interfaz del paciente.

La agenda de demo (`app/agenda.py`) incluye también visitas de **nutrición**, **neumología** y, con sonda, **enfermería**, que el paciente ve en su calendario. Los datos de contacto de la unidad son **ficticios** (`vista_paciente.CONTACT`) y los textos de urgencias y cuidados de la sonda están pendientes de revisión clínica.

## Recorrido de la consulta (basado en cómo trabaja una unidad de ELA)

1. **Agenda**: qué pacientes vienen hoy, ordenados por prioridad.
2. **Ficha**: recomendación, qué ha cambiado, fiabilidad, riesgo de la gastrostomía según la FVC (> 50 % bajo · 30-50 % moderado · < 30 % alto), retraso diagnóstico.
3. **Nueva visita** en el orden de la consulta: ① ALSFRS-R ② función respiratoria ③ nutrición (IMC y cambio de peso) ④ plan: decisión, derivaciones y **próxima revisión, que se cita sola en la agenda** (4, 6 o 12 semanas según el semáforo, o la que elija el médico).
4. **Vista del paciente** para explicárselo.
5. **Próximas semanas** (debajo de la agenda): a quién adelantar la visita y cuántas gastrostomías y VNI habrá que preparar. La pantalla Modelo ya no está en el menú (`?vista=modelo`).

## Enganches para Guillem (`app/ui_clinico.py` y `src/pegasus/db.py`)

Todo es opcional: si no existe, la app usa su versión por defecto y no falla.

| Función | La llama | Dónde aparece |
|---|---|---|
| `ui_clinico.render_guias(res)` | `app.py` | Ficha › Resumen (panel izquierdo, doble llave) |
| `ui_clinico.render_decision(conn, patient_id)` | `app.py` | Ficha › Resumen (panel derecho) |
| `ui_clinico.render_hoja_casa(patient, res, lang)` | `vista_paciente.py` | Interfaz del paciente, abajo (#29). Si no existe: descarga en Markdown |
| `ui_clinico.textos_paciente(lang) -> {"que_es", "preguntas", "senales"}` | `vista_paciente.py` | Sustituye los textos del paciente por los revisados |
| `db.add_decision(conn, patient_id, status, date, note)` | `app.py` (Nueva visita) | Se guarda la decisión del plan. Si no existe, va a las notas de la visita |
| `guidelines.next_review_weeks(light, window)` | `ui.next_review_weeks` | Próxima revisión (ficha, nueva visita y unidad) |

Estados de la decisión: `no_planteada`, `planteada`, `aceptada`, `pospuesta`, `rechazada`, `realizada` (los mismos que en docs/14).

## Enganches para Fabian (`predict.predict_from_frames`)

Si existen, se usan; si no, `app/ui.py` calcula una versión sencilla: `show_r_first` y `r_first_text` (#21), `top_factors[*].reference_text`, `strength` y `domain` (#22), `changes` (#23), `data_quality` (#24).

## Pruebas

`pytest -q` incluye `tests/test_app_ui.py`: abre cada pantalla de las dos interfaces y pulsa los botones principales sobre una copia de la BD.
