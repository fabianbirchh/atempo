# 07 · Guía de desarrollo del equipo

## 1. Puesta en marcha (5 minutos)

```bash
git clone https://github.com/fabianbirchh/bitsxmarato-pegasus.git
cd bitsxmarato-pegasus
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q                 # al principio: todo "skipped" (falta implementar)
streamlit run app/app.py  # esqueleto de la interfaz
```

- **LightGBM** (opcional, solo para el extra) necesita `brew install libomp` en Mac. Alternativa sin instalar nada: `sklearn.ensemble.HistGradientBoostingClassifier`.
- Para usar el paquete desde un notebook: `import sys; sys.path.insert(0, "../src")` y luego `from pegasus import load, events`.

## 2. Mapa del código

```
src/pegasus/
├── config.py    ← rutas, umbrales de eventos, horizontes (DATA_SOURCE: synthetic/raw)
├── load.py      ← paso 1a: cargar y limpiar tablas
├── events.py    ← paso 1b: detectar N, R, muerte      ← EMPEZAR AQUÍ
├── features.py  ← paso 2: dataset de landmarks (variables por visita, sin mirar al futuro)
├── models.py    ← paso 3: línea base, Cox por causa, (extra) gradient boosting
├── evaluate.py  ← paso 4: C-index, AUC, calibración, comparativa
└── viz.py       ← gráficos plotly para notebooks y app
app/app.py       ← interfaz Streamlit (3 vistas)
tests/           ← tests (events contra la verdad sintética)
tools/           ← generador de datos sintéticos
```

Cada función tiene un docstring con **qué recibe, qué devuelve y qué debe hacer** (`TODO`). Implementarla = sustituir `raise NotImplementedError`.

## 3. Orden de trabajo y dependencias

```
load.py ──► events.py ──► features.py ──► models.py ──► evaluate.py
   │            │                             │
   └────────────┴──► viz.py ──► app/app.py ◄──┘
```

| # | Tarea | Depende de | Hecho cuando… |
|---|---|---|---|
| 1 | `load.py` | — | Las 5 tablas cargan con `subject_id` y `day` |
| 2 | `events.py` | 1 | `pytest tests/test_events.py` pasa ✅ |
| 3 | `viz.plot_trajectory` + vista Evolución | 1, 2 | Se ve la línea temporal de un paciente con eventos |
| 4 | `features.py` | 1, 2 | Dataset de landmarks sin fugas de futuro; partición por paciente |
| 5 | `BaselineModel` | 4 | C-index de la línea base calculado |
| 6 | `CauseSpecificCox` | 4 | Curvas de N y R + P(R antes que N) por visita |
| 7 | `evaluate.py` | 5, 6 | Tabla comparativa + gráfico de calibración |
| 8 | App: riesgo, ventana segura, semáforo, factores | 6 | Demo de la vista consulta funcionando |
| 9 | App: vista paciente + máquina del tiempo | 8 | Demo completa |
| 10 | Datos reales | 2–7 | Mismo flujo con `DATA_SOURCE = "raw"` |

**En paralelo desde el minuto 0:** 1–2 (datos), bocetos de la app (3, 8), textos de la vista paciente, lectura sobre Cox por causa.

## 4. Cómo trabajamos con git

- Una **rama por tarea**: `git switch -c events`, `git switch -c app-consulta`…
- Commits pequeños; **pull request** a `main` y que otra persona le eche un vistazo.
- Antes de subir: `pytest -q`.
- **Nunca** `git add -f` en `data/raw` o `data/processed`. El `.gitignore` bloquea CSV/Excel fuera de `data/synthetic/`.

## 5. Datos reales: protocolo

1. Quien tiene acceso a PRO-ACT copia los CSV a `data/raw/` **en su portátil**.
2. Verifica nombres de columnas contra el diccionario y ajusta `load.py` si hace falta.
3. Cambia `DATA_SOURCE = "raw"` en `config.py` **solo en local** (no subir ese cambio).
4. Ejecuta el flujo. Los resultados agregados (métricas, figuras sin datos individuales) sí se pueden compartir.
5. **Nada de IA con los datos reales.** Para pedir ayuda con un error: el mensaje de error, nunca filas.

## 6. Regla de la hackathon sobre IA

> Se puede usar IA como ayuda, pero **no para generar directamente el código final**, y todo el equipo debe entender el código.

Usadla para entender conceptos, diseñar, revisar y depurar. El código de `src/` y `app/` lo escribís vosotros.

## 7. Definición de "listo para la demo"

- [ ] `pytest` en verde.
- [ ] La app arranca con datos sintéticos sin errores.
- [ ] Hay un paciente de demo en el que el semáforo pasa a 🔴 a lo largo de las visitas.
- [ ] Diapositiva de resultados (línea base vs. modelo, calibración) con datos reales si los hay.
- [ ] Vídeo de respaldo grabado.
- [ ] Proyecto en Devpost.
