# 14 · Plan del sábado 12/12 · de ahora a las 18:00

> **Objetivo:** a las 18:00, PEGasus funciona con **resultados reales de PRO-ACT** y con **todas las mejoras P0** ([docs/13](13_producto_explicabilidad.md)), y la demo se ha ensayado una vez. El domingo solo se ensaya y se entrega (Devpost antes de las 12:00).

## Quién hace qué

| Persona | Rol | Tareas | Archivos que son **suyos** |
|---|---|---|---|
| **Fabian** | 🧠 Modelo, datos y explicabilidad (motor) | [#11](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/11) entrenar y evaluar con PRO-ACT (paso 5.5) · [#30](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/30) subgrupos · [#21](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/21), [#22](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/22), [#23](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/23) y [#24](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/24) (lógica) · las 6 preguntas del mentor | `src/pegasus/` (`models`, `evaluate`, `explain`, `predict`, `features`, `events`, `load`, `retrain`), `tools/`, `tests/test_pipeline.py` |
| **Marc** | 🖥️ Interfaz | [#26](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/26) ficha en pestañas (**lo primero**) · mostrar en pantalla lo de #21-#24 · lista de pacientes · diseño general · [#27](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/27) vista de unidad si da tiempo | `app/app.py`, `src/pegasus/viz.py` |
| **Pau** | 🩺 Flujo clínico | [#20](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/20) criterios de las guías (doble llave) · [#25](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/25) registrar la decisión · próxima revisión recomendada (parte de #26) | `src/pegasus/guidelines.py` (nuevo), `src/pegasus/db.py`, `app/ui_clinico.py` (nuevo), `tests/test_clinico.py` (nuevo) |
| **Guillem** | 🎤 Clínica, demo y entrega | [#13](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/13) paciente de demo, guion, diapositiva y Devpost · revisar los textos (castellano y catalán) · [#29](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/29) hoja para casa si da tiempo · validar con el IDIBELL | `docs/`, `README.md`, `demo/` (nuevo), textos de `explain.py` **avisando a Fabian** |

**Regla de oro:** cada uno toca solo **sus** archivos. Si necesitas cambiar un archivo de otro, se lo pides o lo hacéis juntos. Así no hay conflictos al juntar.

## Horario

| Hora | Fabian 🧠 | Marc 🖥️ | Pau 🩺 | Guillem 🎤 |
|---|---|---|---|---|
| **Inicio (30 min)** | Todos: `git pull`, `pip install -r requirements.txt`, `pytest -q`, `streamlit run app/app.py`; leer [docs/13](13_producto_explicabilidad.md) §2-5 y este documento | ← | ← | ← |
| **Bloque 1 (hasta las 13:00)** | Entrenar con PRO-ACT y las 2 variantes de sensibilidad; tabla de resultados; subgrupos | **#26 pestañas** (en la primera hora); después maquetar las pestañas «Resumen» y «Por qué» con datos de ejemplo | `guidelines.py` + tests (#20); tabla `decisions` en `db.py` (#25) | Elegir el paciente de demo sintético; primer guion; esqueleto de Devpost |
| 🚩 **13:00 · juntar** | Todos pasan su rama a `main` con `pytest -q` en verde; 10 min de puesta en común | ← | ← | ← |
| **Bloque 2 (13:00-17:00)** | #21-#24 en `predict.py` y `explain.py` (con el contrato de abajo); las 6 preguntas del mentor con cifras reales | Conectar #21-#24 en la pantalla; pulir la lista; #27 si va bien | Interfaz de la doble llave y de la decisión en `app/ui_clinico.py`; próxima revisión | Diapositiva de resultados (con la tabla de Fabian); revisar los textos; hoja para casa (#29) |
| 🚩 **15:30 · juntar** | Igual que a las 13:00 | ← | ← | ← |
| 🧊 **17:00 · congelar** | A partir de aquí solo se arreglan errores | ← | ← | ← |
| **17:00-18:00** | **Ensayo completo de la demo** con cronómetro (Guillem lo dirige) y lista de arreglos para el domingo | ← | ← | ← |

## Contratos: qué se pasan las partes

Para trabajar en paralelo, **Marc y Pau pueden programar desde ya con datos de ejemplo** usando estos formatos. Si un campo aún no existe, se lee con `.get()` y un valor por defecto.

### Fabian → Marc: campos nuevos en `predict.predict_from_frames(...)`

```python
res["prediction"]["show_r_first"]   # bool: False si P(N o R a 12 m) < 20 %  (#21)
res["prediction"]["r_first_text"]   # "Si aparece uno de los dos, probablemente la respiración (94 de cada 100)"

res["top_factors"]["N"|"R"] = [{     # (#22) ya existe; se añaden campos
    "label": "Subescala bulbar", "value": 10.0,
    "domain": "deglución" | "respiración" | "nutrición" | "velocidad" | "perfil",
    "reference": 11.0,                                  # paciente típico en el mismo momento
    "reference_text": "lo típico a los 24 meses: 11",
    "direction": "+" | "-", "strength": 0.0-1.0,        # para dibujar una barra
}]

res["changes"] = [{                  # (#23) frente a la visita anterior; [] si es la primera
    "label": "FVC (% del teórico)", "before": 78.0, "after": 65.0,
    "delta_text": "78 → 65 (−13)", "event": "R", "direction": "+",
}]

res["data_quality"] = {              # (#24)
    "missing": [{"variable": "fvc_last", "text": "Sin FVC en esta visita: se ha usado un valor típico"}],
    "confidence": "alta" | "media" | "baja",
    "reasons": ["Faltan 2 datos clave", "Paciente distinto de los de entrenamiento (edad 82)"],
}
```

### Pau → Marc: `src/pegasus/guidelines.py` y `db.py`

```python
guidelines.check(features: dict) -> {
    "criteria": [{"key": "dysphagia", "label": "Disfagia (ítem 3 ≤ 2)", "met": True | False | None,
                  "value_text": "ítem 3 = 3", "source": "AAN/EFNS"}, ...],  # dysphagia, weight_loss, bmi, fvc_safe
    "indicated": bool,          # las guías ya indican plantear la PEG
    "safe_now": bool | None,    # FVC > 50 %
    "summary": "Las guías aún no lo indican, pero …",   # cruza guías y semáforo del modelo
}
guidelines.next_review_weeks(traffic_light: str, safe_window_months: float | None) -> int

db.add_decision(conn, patient_id, status, decision_date, note=None)
db.get_decisions(conn, patient_id) -> pd.DataFrame
db.latest_decision(conn, patient_id) -> dict | None
# status ∈ {"no_planteada", "planteada", "aceptada", "pospuesta", "rechazada", "realizada"}
```

Pau escribe los componentes de pantalla en `app/ui_clinico.py` (`render_guias(res)`, `render_decision(conn, patient_id)`) y **Marc solo los llama** desde la pestaña que toque.

## Normas

- **Una rama por tarea:** `git checkout -b 26-pestanas`. Al juntar: `git pull origin main`, `pytest -q` y fusionar.
- **Datos reales:** solo los usa Fabian, en su portátil. **Nunca** en GitHub ni en la demo (la demo es con pacientes **sintéticos**). Antes de cada commit, mirad `git status`.
- **Streamlit no recarga los módulos de `src/`:** si sale un error raro después de cambiar el código, reiniciad `streamlit run`.
- **IA:** permitida (código y análisis), revisando lo que sale. Cada uno tiene que saber explicar su parte en la demo.
- **Bloqueado más de 20 minutos → avisad por el grupo.**

## Cómo sabremos que hemos acabado (18:00)

- [ ] Tabla de resultados reales (C-index, calibración, Lizio, subgrupos) en un informe agregado que **sí** se puede subir.
- [ ] Las 6 preguntas del mentor respondidas con cifras reales en el README.
- [ ] Ficha en pestañas, con doble llave, decisión, qué ha cambiado, confianza y próxima revisión.
- [ ] `pytest -q` en verde y las 5 pantallas sin errores.
- [ ] Paciente de demo elegido, guion escrito y un ensayo hecho.
- [ ] Borrador de Devpost.
