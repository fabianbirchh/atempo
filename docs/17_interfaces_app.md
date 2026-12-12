# 16 · Las dos interfaces de la app y dónde se engancha cada uno

La app tiene **dos interfaces**, que se eligen arriba en la barra lateral:

| Interfaz | Para quién | Dónde está el código | Qué muestra |
|---|---|---|---|
| **Equipo clínico** | Neuróloga, enfermera gestora de casos, unidad | `app/app.py` (+ `app/ui.py`, `app/agenda.py`) | Menú arriba: Agenda (visitas del día y «Próximos 3 meses»), Pacientes (pantalla inicial; la ficha se abre al pulsar un paciente), Nueva visita |
| **Paciente** | La persona y su familia, **en la consulta** (D1) | `app/vista_paciente.py` | Cuatro pestañas: **Tu situación** (mensaje con el color del estado, cuándo hablarlo, números solo si los pide con pictograma (D3), próxima cita con mini calendario y lista de visitas, a quién llamar y cuándo es del 112) · **La gastrostomía** (qué es y el proceso paso a paso; con sonda: **Tu sonda**, sus cuidados) · **Preparar la visita** (preguntas, «qué es importante para ti», cómo te sientes, notas propias, qué observar) · **Para la familia** (texto, recursos y hoja para casa en HTML imprimible). Botón **Escuchar** con la voz del navegador |

La interfaz del paciente se abre al entrar con el perfil de paciente; la ficha del equipo ya no tiene botón para saltar a ella.

La agenda de demo (`app/agenda.py`) incluye también visitas de **nutrición**, **neumología** y, con sonda, **enfermería**, que el paciente ve en su calendario. Los datos de contacto de la unidad son **ficticios** (`vista_paciente.CONTACT`) y los textos de urgencias y cuidados de la sonda están pendientes de revisión clínica.

## Recorrido de la consulta (basado en cómo trabaja una unidad de ELA)

1. **Pacientes** (al entrar) y **Agenda**: toda la unidad por urgencia, y quién viene hoy.
2. **Pacientes**: agrupados por lo que toca hacer: *hablar de la gastrostomía*, *vigilar de cerca*, *decisión tomada*, *estables* y *con sonda*. Los importados de PRO-ACT van aparte, en «Cerrados».
3. **Ficha**: arriba, «Nueva visita» y la **línea de tiempo de las visitas** (cada punto, del color de lo que recomendó Atempo ese día; al pulsarlo se ve el pronóstico tal como salió). Debajo, el **bloque de la decisión** (#25): a la izquierda *lo que recomienda Atempo* y por qué (ventana segura, riesgo a 6 meses, los dos factores que más pesan y el riesgo del procedimiento según la FVC); a la derecha *lo que se ha decidido con la persona* (se ha planteado · acepta · prefiere esperar hasta… · no la quiere · colocada), con nota e historial. Si no la quiere o prefiere esperar, la lista deja de insistir; vuelve a avisar solo si la situación empeora o se cumple el plazo (`pegasus/decisions.py`). «Gastrostomía colocada» registra también el evento; VNI y fallecimiento, en el enlace de debajo. Después, una tira con las cifras clave, *qué ha cambiado* y *cuánto fiarse*, y cinco secciones que se recuerdan: Pronóstico (curvas a 12 meses; la ventana segura, contada desde hoy, va en el «por qué» de la decisión), Evolución, ¿Por qué?, Explicar (textos para el equipo, el paciente o la familia) y ¿Y si…? (simulador).
4. **Nueva visita** (desde «Nueva cita» de la agenda, el menú, una cita de hoy o la ficha): primero se elige *paciente ya registrado* (buscador, con los citados hoy arriba) o *paciente nuevo* (alta y primera visita a la vez); siempre hay una flecha para volver. Después, en el orden de la consulta: ① medidas de hoy (fecha, FVC, peso) ② ALSFRS-R, con lo que significa cada respuesta. Al guardar, **la próxima revisión se cita sola en la agenda** (4, 6 o 12 semanas según el nivel de alerta) y se abre la ficha con lo que ha cambiado.
5. **Vista del paciente**: la persona la ve al entrar con su perfil; desde la ficha, «Explicar» redacta el texto para ella o su familia.
6. **Próximos 3 meses** (en la agenda): quién necesita cita o adelantarla, cuántas gastrostomías y VNI habrá que preparar y cómo están hoy los pacientes. La pantalla Modelo ya no está en el menú (`?vista=modelo`).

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
