# 14 · Plan del sábado 12/12 · de ahora a las 18:00

> **Objetivo:** a las 18:00, PEGasus funciona con **resultados reales de PRO-ACT**, un **modelo ampliado y validado**, y **todas las mejoras P0** de la app ([docs/13](13_producto_explicabilidad.md)). La presentación se decide después (Devpost antes del domingo a las 12:00).

## Quién hace qué

Dos parejas. **La presentación (guion, diapositiva, Devpost) se decide más adelante**; hoy el objetivo es que el modelo y la app queden bien.

### 🧠 Pareja Modelo · Fabian + Pau

| Persona | Tareas | Archivos que son **suyos** |
|---|---|---|
| **Fabian** | **Antes de entrenar:** decisiones del modelo [docs/15](15_decisiones_modelo.md) ([#35](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/35), [#36](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/36)) · [#11](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/11) entrenar y evaluar con PRO-ACT (paso 5.5) y las 2 variantes de sensibilidad · lógica de [#21](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/21), [#22](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/22), [#23](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/23) y [#24](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/24) (lo que Marc enseña en pantalla) · las 6 preguntas del mentor con cifras reales | `models.py`, `predict.py`, `explain.py`, `retrain.py`, `tools/train.py`, `tests/test_pipeline.py` |
| **Pau** | **Ampliar el modelo y buscar más** (mismo método que [docs/15](15_decisiones_modelo.md)): [#32](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/32) validar nuestros eventos con las **fechas reales de gastrostomía** · [#33](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/33) variables nuevas (creatinina, albúmina, bicarbonato, cloruro, El Escorial) · [#30](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/30) subgrupos · [#28](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/28) pacientes como este · [#37](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/37) modelo retador y robustez · [#34](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/34) cono de FVC si da tiempo | `load.py`, `events.py`, `features.py` (**las variables nuevas, avisando a Fabian antes de juntar**), `evaluate.py`, `src/pegasus/similar.py` (nuevo), `tools/` de análisis nuevos, `reports/` agregados |

**Qué hay para ampliar** (mirado el 12/12 en PRO-ACT):

| Fuente | Pacientes | Para qué |
|---|---|---|
| Eventos adversos: *Gastrostomy* / *Gastrostomy tube insertion* | ~570 | **Fecha real de la PEG** → validar N (¿cuánto antes la detecta la escala?) y separar «necesidad» de «decisión», como pidió el mentor |
| Eventos adversos: *Respiratory failure*, *Tracheostomy*, *Aspiration*, *Pneumonia* | 1.409 · 86 · 134 · 499 | Validar R; complicaciones de llegar tarde |
| Analíticas: **creatinina** | 10.097 | Marcador de masa muscular y pronóstico en ELA |
| Analíticas: **albúmina** | 7.837 | Estado nutricional |
| Analíticas: **bicarbonato** / cloruro | 8.088 / 9.102 | Bicarbonato alto = se retiene CO₂ → señal temprana de fallo respiratorio |
| El Escorial | 5.405 | Certeza diagnóstica |
| Neurofilamentos | 916 | Pocos pacientes: solo exploratorio |

**Regla:** una variable nueva entra en el modelo solo si **mejora el C-index o la calibración en prueba** y tiene sentido clínico. Si no, se documenta como «probada y descartada», que también es un resultado.

### 🖥️ Pareja App · Marc + Guillem

| Persona | Tareas | Archivos que son **suyos** |
|---|---|---|
| **Marc** | [#26](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/26) ficha en pestañas (**lo primero**) · mostrar en pantalla #21-#24 · lista de pacientes y diseño general · [#27](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/27) vista de unidad si da tiempo | `app/app.py`, `src/pegasus/viz.py` |
| **Guillem** | [#20](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/20) criterios de las guías (doble llave) · [#25](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/25) registrar la decisión · próxima revisión recomendada (parte de #26) · revisar los textos de paciente y familia (castellano y catalán) · [#29](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/29) hoja para casa si da tiempo | `src/pegasus/guidelines.py` (nuevo), `src/pegasus/db.py`, `app/ui_clinico.py` (nuevo), `tests/test_clinico.py` (nuevo); los textos de `explain.py` **avisando a Fabian** |

**Regla de oro:** cada uno toca solo **sus** archivos. Si necesitas cambiar un archivo de otro, se lo pides o lo hacéis juntos. Así no hay conflictos al juntar.

## Horario

| Hora | Fabian 🧠 | Pau 🧠 | Marc 🖥️ | Guillem 🖥️ |
|---|---|---|---|---|
| **Inicio (30 min)** | Todos: `git pull`, `pip install -r requirements.txt`, `pytest -q`, `streamlit run app/app.py`; leer [docs/13](13_producto_explicabilidad.md) §2-5 y este documento. Fabian y Pau: `python tools/setup_data.py --github` (baja los datos reales del repo **privado** `bitsxmarato-pegasus-data` y comprueba que cargan) | ← | ← | ← |
| **Bloque 1 (hasta las 13:00)** | Entrenar con PRO-ACT y las 2 variantes; tabla de resultados | #32 validar eventos con las fechas reales de PEG; empezar #33 (cargar analíticas) | **#26 pestañas** (en la primera hora); maquetar «Resumen» y «Por qué» con datos de ejemplo | `guidelines.py` + tests (#20); tabla `decisions` en `db.py` (#25) |
| 🚩 **13:00 · juntar** | Todos pasan su rama a `main` con `pytest -q` en verde; 10 min de puesta en común (Pau cuenta qué ha salido de #32) | ← | ← | ← |
| **Bloque 2 (13:00-17:00)** | #21-#24 en `predict.py` y `explain.py`; reentrenar si #33 aporta; las 6 preguntas del mentor | #33 probar las variables nuevas (¿mejoran?); #30 subgrupos; #28 pacientes como este | Conectar #21-#24 en la pantalla; pulir la lista; #27 si va bien | Interfaz de la doble llave y de la decisión en `app/ui_clinico.py`; próxima revisión; revisar los textos |
| 🚩 **15:30 · juntar** | Igual que a las 13:00 | ← | ← | ← |
| 🧊 **17:00 · congelar** | A partir de aquí solo se arreglan errores | ← | ← | ← |
| **17:00-18:00** | **Probar la app entera juntos** con 3-4 pacientes de demo; lista de arreglos para el domingo; decidir cómo presentamos | ← | ← | ← |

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

### Guillem → Marc: `src/pegasus/guidelines.py` y `db.py`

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

Guillem escribe los componentes de pantalla en `app/ui_clinico.py` (`render_guias(res)`, `render_decision(conn, patient_id)`) y **Marc solo los llama** desde la pestaña que toque.

### Pau → Fabian: variables nuevas

Cada variable nueva va en `features.FEATURES` y `FEATURE_LABELS`, calculada **solo con datos hasta la visita** (landmarking: el valor más reciente ≤ el día de la visita y, si hay al menos 2, su pendiente). Pau las prueba en una rama con `tools/train.py`; Fabian decide con él si entran en el modelo principal.

## Normas

- **Una rama por tarea:** `git checkout -b 26-pestanas`. Al juntar: `git pull origin main`, `pytest -q` y fusionar.
- **Datos reales:** están en el repo **privado** [`bitsxmarato-pegasus-data`](https://github.com/fabianbirchh/bitsxmarato-pegasus-data); se bajan con `python tools/setup_data.py --github`. **Nunca** se copian al repo del código, que será público para Devpost. **Nunca** en GitHub ni en la demo (la demo es con pacientes **sintéticos**). Antes de cada commit, mirad `git status`.
- **Streamlit no recarga los módulos de `src/`:** si sale un error raro después de cambiar el código, reiniciad `streamlit run`.
- **IA:** permitida (código y análisis), revisando lo que sale. Cada uno tiene que saber explicar su parte en la demo.
- **Bloqueado más de 20 minutos → avisad por el grupo.**

## Cómo sabremos que hemos acabado (18:00)

- [ ] Tabla de resultados reales (C-index, calibración, Lizio, subgrupos) en un informe agregado que **sí** se puede subir.
- [ ] Eventos validados con las fechas reales de gastrostomía (#32).
- [ ] Variables nuevas probadas: las que mejoran, dentro; las que no, documentadas (#33).
- [ ] Las 6 preguntas del mentor respondidas con cifras reales en el README.
- [ ] Ficha en pestañas, con doble llave, decisión, qué ha cambiado, confianza y próxima revisión.
- [ ] `pytest -q` en verde y las 5 pantallas sin errores.
- [ ] Decidido cómo presentamos (guion y Devpost se hacen el domingo por la mañana o esta noche).
