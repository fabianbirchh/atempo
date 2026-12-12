# 07 · Guía de desarrollo del equipo

## 1. Puesta en marcha (5 minutos)

```bash
git clone https://github.com/fabianbirchh/bitsxmarato-pegasus.git
cd bitsxmarato-pegasus
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q                 # 11 tests
python tools/train.py     # entrena el modelo con datos sintéticos
streamlit run app/app.py  # la app del médico
```

- **LightGBM** (opcional, solo para el extra) necesita `brew install libomp` en Mac. Alternativa sin instalar nada: `sklearn.ensemble.HistGradientBoostingClassifier`.
- Narrador: copiad `.env.example` a `.env`. Por defecto `LLM_PROVIDER=templates` (no necesita nada). Para Gemini, poned vuestra `GEMINI_API_KEY`; para local, instalad [Ollama](https://ollama.com) y `ollama pull llama3.2:3b`.
- Para usar el paquete desde un notebook: `import sys; sys.path.insert(0, "../src")` y luego `from pegasus import load, events`.

## 2. Mapa del código

```
src/pegasus/
├── config.py    ← rutas, umbrales de eventos, horizontes, BD, LLM (DATA_SOURCE: synthetic/raw)
├── load.py      ← paso 1a: cargar y limpiar tablas
├── events.py    ← paso 1b: detectar N, R, muerte      ← EMPEZAR AQUÍ
├── features.py  ← paso 2: dataset de landmarks (variables por visita, sin mirar al futuro)
├── models.py    ← paso 3: línea base, Cox por causa con LASSO, (extra) gradient boosting
├── evaluate.py  ← paso 4: C-index, AUC, calibración, curva de decisión, métricas en el umbral
├── registry.py  ← versiones del modelo: guardar, listar, cargar vigente, promover
├── retrain.py   ← modelo adaptativo: recalibrar / reentrenar + puerta de calidad
├── db.py        ← SQLite: pacientes, visitas, predicciones, resultados
├── predict.py   ← pronóstico de un paciente de la BD con el modelo vigente
├── explain.py   ← salida estructurada (JSON) + textos con plantillas
├── narrator.py  ← LLM que redacta: Gemini · Ollama · plantillas
└── viz.py       ← gráficos plotly para notebooks y app
app/app.py       ← interfaz Streamlit (Pacientes · Ficha · Nueva visita · Nuevo paciente · Modelo)
tests/           ← tests (events contra la verdad sintética)
tools/           ← generador de datos sintéticos
.env.example     ← LLM_PROVIDER, GEMINI_API_KEY… (copiar a .env, que no se sube)
```

Arquitectura completa: [08_arquitectura.md](08_arquitectura.md).

Todo está implementado y comentado en castellano. Cada función tiene un docstring con qué recibe, qué devuelve y por qué. Antes de la demo, cada uno debería poder explicar su parte (ver §6).

## 3. Orden de trabajo y dependencias

```
load ─► events ─► features ─► models ─► evaluate ─► registry ─► retrain
                                 │                     │
db ──────────────────────────► predict ◄───────────────┘
                                 │
                              explain ─► narrator
                                 │
                       viz ─► app/app.py
```

| # | Tarea | Depende de | Hecho cuando… |
|---|---|---|---|
| 1 | `load.py` | — | Las 5 tablas cargan con `subject_id` y `day` |
| 2 | `events.py` | 1 | `pytest tests/test_events.py` pasa ✅ |
| 3 | `db.py` + pantallas Pacientes / Nuevo paciente / Nueva visita | — | Se crean pacientes y visitas y se ven en la lista |
| 4 | `viz.plot_trajectory` + ficha | 3 | Se ve la evolución de un paciente de la BD |
| 5 | `features.py` | 1, 2 | Landmarks sin fugas de futuro; partición por paciente |
| 6 | Línea base + Cox LASSO | 5 | Curvas de N y R + P(R antes que N); HR con IC |
| 7 | `evaluate.py` | 6 | C-index, AUC, calibración, curva de decisión, sensibilidad en el umbral |
| 8 | `registry.py` + `predict.py` | 3, 6 | Al guardar una visita, sale el pronóstico con el modelo vigente |
| 9 | `explain.py` (plantillas) | 8 | Texto para médico, paciente y familia sin LLM |
| 10 | `narrator.py` | 9 | Gemini u Ollama redactan; si fallan, plantillas |
| 11 | `retrain.py` + pantalla 🧠 Modelo | 7, 8 | v2 vs. v1 y botón "Promover" |
| 12 | Datos reales | 2–7 | Mismo flujo con `DATA_SOURCE = "raw"` |

**En paralelo desde el minuto 0:** 1–2 (datos), 3 (BD y pantallas, no depende del modelo), textos de las plantillas, lectura sobre Cox por causa y LASSO.

## 4. Cómo trabajamos con git

- Una **rama por tarea**: `git switch -c events`, `git switch -c app-consulta`…
- Commits pequeños; **pull request** a `main` y que otra persona le eche un vistazo.
- Antes de subir: `pytest -q`.
- **Nunca** `git add -f` en `data/raw` o `data/processed`. El `.gitignore` bloquea CSV/Excel fuera de `data/synthetic/`.

## 4.b Datos reales en tu portátil

Los datos reales (PRO-ACT, VOC-ALS) están en el repo **privado** [`bitsxmarato-pegasus-data`](https://github.com/fabianbirchh/bitsxmarato-pegasus-data) (pide acceso a Fabian):

```bash
python tools/setup_data.py --github
```

Lo clona en `data/_private/`, descomprime PRO-ACT en `data/raw/`, copia VOC-ALS a `data/voc/` y comprueba que se cargan. Todo eso está ignorado por git: **nunca** se copian al repo del código, que será público para Devpost.

## 5. Datos reales: protocolo

1. Quien tiene acceso descarga de Slack (DM de djg) `2026_07_28_PROACT_ALL_FORMS.zip`, lo descomprime y copia los CSV a `data/raw/` **en su portátil**. Ni el zip ni los CSV se suben (el `.gitignore` bloquea `data/raw/` y los `.zip`).
2. `python tools/check_data.py`: muestra solo nombres de archivo, columnas y recuentos. Si algo falla, ajustad `FILE_KEYWORDS` / `ITEM_COLUMNS` en `load.py` (esa salida sí se puede compartir).
3. `python tools/train.py --data raw --tune --promote`: entrena, evalúa y activa el modelo. No hace falta tocar `config.py` (también vale `PEGASUS_DATA=raw`).
4. Los resultados agregados (`reports/resultados_raw.md`, la tabla que imprime el script) sí se pueden compartir; `data/processed/`, `models/` y la BD se quedan en local.
5. **IA con los datos reales:** la organización lo autorizó el 11/12 (*"Podéis utilizar IA para analizar los datos sin ningún problema, siempre que reviséis los resultados y comprobéis que sean correctos"*). Revisamos y comprobamos todo lo que salga. Los datos siguen sin subirse a GitHub.

## 6. Regla de la hackathon sobre IA

> **Actualización (11/12):** la organización ha confirmado que **se puede usar IA para escribir el código**. El código de `src/`, `app/` y `tools/` lo ha escrito Claude con nosotros, comentado en castellano.

Lo que **no cambia**:
- **Datos reales:** la organización autorizó (11/12) usar IA para analizar los datos, revisando y comprobando los resultados. Los datos no salen del portátil ni se suben a GitHub; lo que se publica son resultados agregados.
- **Todo el equipo debe entender el código** (lo evalúa el jurado: "aprendizaje"). Reparto para explicarlo en la demo: datos y eventos · modelo y métricas · app y narrador.

## 7. Definición de "listo para la demo"

- [ ] `pytest` en verde.
- [ ] La app arranca con datos sintéticos sin errores.
- [ ] Hay un paciente de demo en el que el semáforo pasa a 🔴 a lo largo de las visitas.
- [ ] Diapositiva de resultados (línea base vs. modelo, calibración) con datos reales si los hay.
- [ ] Vídeo de respaldo grabado.
- [ ] Proyecto en Devpost.
