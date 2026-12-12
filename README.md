<p align="center"><img src="assets/brand/atempo-logo.svg" alt="Atempo" height="64"></p>

# Atempo: comer y respirar, a tiempo

> *Menjar i respirar, a temps.* El momento justo para la gastrostomía en la ELA.

> **bitsxLaMarató 2026**: hackathon por las enfermedades neurodegenerativas y neuromusculares (FIB · UPC, 11–13 de diciembre de 2026)
> **Reto:** *Menjar i respirar amb seguretat: quan és el moment de la gastrostomia en l'ELA?*, propuesto por el **IDIBELL** (Hospital de Bellvitge)

**Atempo** = *a temps* (catalán), *a tiempo* (castellano) y *a tempo* (en música, volver al ritmo). La gastrostomía (PEG, *Percutaneous Endoscopic Gastrostomy*) es el tubo que permite alimentarse directamente al estómago. **Atempo** quiere ayudar a que llegue **a tiempo**: ni tan pronto que no hiciera falta, ni tan tarde que sea peligroso.

> Identidad de marca: [docs/16_identidad.md](docs/16_identidad.md). El proyecto se llamó **PEGasus** hasta el 12/12; el paquete de Python sigue llamándose `pegasus` para no romper las ramas abiertas.

---

## El problema en una frase

En la ELA empeoran a la vez **la capacidad de tragar** y **la de respirar**. La gastrostomía es más segura **antes** de que la respiración se debilite. **Para cada paciente, en cada visita, ¿qué llegará antes y cuánto margen queda?**

## Nuestra respuesta

**La herramienta que el neurólogo tendría en la consulta.** Una aplicación web local donde están **sus pacientes**, puede **añadir pacientes y visitas nuevas**, y un **modelo entrenado y explicable** da al momento el pronóstico. Es de **apoyo a la decisión**, no de decisión.

En cada visita:

1. Estima la probabilidad de **necesitar soporte nutricional** (N) y **ventilación no invasiva** (R) en los próximos 3, 6 y 12 meses.
2. Calcula **qué es más probable que llegue antes**, y por tanto **cuánto margen queda para una gastrostomía segura**: lo llamamos la **"ventana segura"**.
3. **Explica** qué factores pesan en ese paciente concreto (modelo de Cox con LASSO: pocas variables, hazard ratios con intervalo de confianza).
4. Un **narrador LLM** (Gemini, local con Ollama, o plantillas) lo **redacta** para el **médico**, el **paciente** o la **familia**. *El LLM no sabe nada de medicina ni decide nada: solo pone en palabras lo que el modelo ha calculado.*
5. **Es adaptativo** 🔄:
   - la predicción de cada paciente **se actualiza en cada visita**;
   - el modelo **se recalibra** con los pacientes del propio hospital;
   - **se reentrena** cuando se conocen resultados nuevos, con **versiones** y una **puerta de calidad**: la versión nueva solo sustituye a la vigente si no empeora, y lo aprueba un humano.

Lo evaluamos con **métricas clínicas, no *accuracy***: discriminación (C-index, AUC a 3/6/12 meses), **calibración** y **utilidad clínica** (curva de decisión), priorizando la **sensibilidad** en el nivel de alerta.

```
📋 Pacientes ─► 🧑‍⚕️ Ficha: evolución + pronóstico + ventana segura + explicación
                  ▲
➕ Nueva visita ──┘ (ALSFRS-R, FVC, peso) → el modelo recalcula al momento
🧠 Modelo: métricas, versiones, "reentrenar con datos nuevos" → candidato vs. vigente → promover
```

Detalle técnico en [docs/08_arquitectura.md](docs/08_arquitectura.md).

```
   Visita 1        Visita 2        Visita 3        Visita 4  ← hoy
  ───●───────────────●───────────────●───────────────●─────────────────▶ tiempo
                                                     │
                     ventana segura para la PEG      │ ◀── se cierra en ~4 meses
  Nutrición (N)   ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░▒▒▒▒▓▓▓▓████  P(6 m) = 35 %
  Respiración (R) ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░▒▒▓▓▓████████  P(6 m) = 55 %  ← llega antes
                                                     ⚠ Valorar adelantar la gastrostomía
```

## Por qué es nuevo

Los modelos publicados (p. ej. Lizio et al., 2026) usan **pocos pacientes**, hacen **una única predicción** y **no modelan juntas** nutrición y respiración. Es justo el hueco que señaló el IDIBELL en la presentación del reto. Nosotros:

| Ellos | Atempo |
|---|---|
| Una predicción en un momento | **Predicción dinámica** que se recalcula en cada visita (*landmarking*) |
| Solo nutrición | **Nutrición vs. respiración vs. fallecimiento** como **riesgos competitivos** |
| Cohortes pequeñas | Miles de pacientes de PRO-ACT |
| Validación interna | **Validación dejando fuera ensayos enteros** + **calibración** + **validación externa del modelo de Lizio en PRO-ACT** |
| Número para el médico | **Explicación por paciente** + **narrador para médico, paciente y familia** |
| Modelo fijo | **Modelo adaptativo**: recalibración local y reentreno con versiones y control de calidad |
| Artículo científico | **Herramienta de consulta**: pacientes, visitas nuevas, pronóstico al momento |

## Estructura del repositorio

```
.
├── README.md                ← estás aquí
├── docs/
│   ├── 00_analisis_retos.md ← análisis de los 4 retos y por qué elegimos este
│   ├── 01_reto.md           ← el reto desglosado (web + presentación en directo)
│   ├── 02_enfoque.md        ← cómo lo resolvemos: eventos, variables, modelos, evaluación
│   ├── 03_datos.md          ← fuentes de datos, acceso y restricciones
│   ├── 04_producto.md       ← vistas, ideas creativas y guion de la demo
│   ├── 05_etica.md          ← caso médico: límites, comunicación, privacidad
│   ├── 06_plan.md           ← plan por horas, reparto, riesgos y preguntas al IDIBELL
│   ├── 07_guia_desarrollo.md← 👈 EMPEZAD AQUÍ: puesta en marcha, mapa del código, orden de tareas
│   ├── 08_arquitectura.md   ← app del médico, BD, modelo adaptativo, métricas, narrador LLM
│   ├── 09_novedades_slack.md← datos recibidos, sesgos que pide el mentor, línea base de Lizio
│   ├── 10_paso_a_paso.md    ← 👣 HOJA DE RUTA: lo recorremos paso a paso
│   ├── 11_datos_reales.md   ← 📊 PRO-ACT: qué contiene, problemas resueltos, pacientes y eventos
│   ├── 12_voz_voc_als.md    ← 🎙️ VOC-ALS: ¿la voz avisa antes de que falle la deglución?
│   ├── 13_producto_explicabilidad.md ← 🧭 revisión de la app: decisiones, propuestas P0/P1/P2
│   ├── 14_plan_sabado.md    ← 📅 sábado: dos parejas (modelo y app), horario y contratos
│   ├── 15_decisiones_modelo.md ← 🧠 qué cambiamos en el modelo antes de entrenar y cómo lo medimos
│   └── 18_modelo_explicado.md  ← 📖 el modelo explicado en lenguaje claro (empieza por aquí)
├── data/                    ← ⚠ los datos reales NUNCA se suben (ver data/README.md)
│   └── synthetic/           ← 3.000 pacientes sintéticos con formato PRO-ACT
├── src/pegasus/             ← código: datos → eventos → modelo → evaluación · BD · versiones/reentreno · predicción · explicación · narrador
├── app/app.py               ← la app del médico (Pacientes · Ficha · Nueva visita · Nuevo paciente · Modelo)
├── tests/                   ← eventos contra la "verdad" sintética + pipeline y app
├── notebooks/               ← exploración y experimentos
├── tools/                   ← train.py (entrenar), check_data.py (comprobar datos), analyze_voc.py (voz), generador sintético
└── reports/                 ← resultados agregados del entrenamiento (resultados_synthetic.md)
```

## 📍 Dónde estamos (12/12, mediodía)

| | Estado |
|---|---|
| Reto elegido | ✅ Reto 1 (IDIBELL): ¿cuándo poner la gastrostomía en la ELA? |
| Código (modelo, evaluación, app, narrador) | ✅ Implementado y probado con sintéticos ([qué hay](#qué-hay-implementado)) |
| Datos reales PRO-ACT | ✅ Cargados y analizados: 9.421 pacientes, 83.614 visitas ([docs/11](docs/11_datos_reales.md)) |
| Voz VOC-ALS | ✅ Analizada ([docs/12](docs/12_voz_voc_als.md)) |
| IA | ✅ La organización permite usarla para el código y para analizar los datos, revisando los resultados |
| Decisiones sobre los datos | ✅ Tomadas y justificadas, con sensibilidad ([docs/11 §6](docs/11_datos_reales.md#6-decisiones-tomadas-1112)) |
| Revisión de pacientes | ✅ Hecha: dataset entero + 8 casos a mano; corregidos los eventos falsos por valores aislados ([docs/11 §7](docs/11_datos_reales.md#7-revisión-de-pacientes-paso-16-1112)) |
| Revisión de producto y explicabilidad | ✅ Hecha: 13 hallazgos, 12 decisiones, propuestas priorizadas en las issues #20-#31 ([docs/13](docs/13_producto_explicabilidad.md)) |
| Decisiones del modelo | ✅ Modelo final v8 explicado en [docs/18](docs/18_modelo_explicado.md). Implementadas (M1-M23) y lanzadas de una vez en MareNostrum 5; el modelo definitivo se elige con validación cruzada ([docs/15](docs/15_decisiones_modelo.md)) |
| Validación con fechas reales | ✅ La regla de sonda detecta el 84 % de las gastrostomías reales (70 % en la misma visita). **El 51 % se hicieron con FVC < 50 %: tarde según las guías** ([informe](reports/validacion_eventos.md)) |
| App | ✅ Todo junto en `main` (13:15): entrada con login y dos interfaces (equipo clínico / paciente), agenda, vista de unidad, ficha con #21-#24, «pacientes como este» (#28), equidad (#30) y umbral por relación de daños; narrador con Gemini |
| **Hoy (sábado)** | Reparto en [docs/14](docs/14_plan_sabado.md): **Fabian + Pau** modelo (y ampliarlo) · **Marc + Guillem** app. Congelar a las 17:00; la presentación se decide después |

## Cómo ejecutarlo

> 👣 **Vamos paso a paso:** [docs/10_paso_a_paso.md](docs/10_paso_a_paso.md) es la hoja de ruta (qué hacemos, dónde está y cuándo está hecho).

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q                          # 53 tests: eventos, sin fugas, probabilidades válidas, cono FVC, app, narrador
python tools/train.py --tune       # entrena con datos sintéticos (~1 min) → models/v1 + reports/
streamlit run app/app.py           # la app del médico (si no hay modelo, lo entrena sola)
```

**Con los datos reales de PRO-ACT** (en local y sin subir nada; ver [docs/07](docs/07_guia_desarrollo.md#5-datos-reales-protocolo)):

```bash
python tools/check_data.py                          # ¿están las tablas y columnas? (solo nombres y recuentos)
python tools/train.py --data raw --tune --promote   # entrena, evalúa y activa el modelo real
```

La app sigue mostrando pacientes **sintéticos** de demo; el modelo que predice es el que esté activo.

### Qué hay implementado

| Pieza | Dónde | Qué hace |
|---|---|---|
| Datos | `load.py` | Lee las tablas de PRO-ACT (nombres de columna flexibles), unifica escala antigua/revisada, FVC, peso |
| Eventos | `events.py` | N (ítem 3 ≤ 1 o 5b), R (ítem 12 ≤ 3), muerte; eventos de "necesidad" (peso −10 %, FVC < 50 %) |
| Variables | `features.py` | 24 candidatas por visita usando **solo el pasado** (landmarking); ΔFS, pendientes, FVC, peso, King's |
| Modelos | `models.py` | **Cox por causa + LASSO** (riesgos competitivos N/R/muerte) · línea base ΔFS · **Lizio 2026 AF-PM** |
| Evaluación | `evaluate.py` | C-index, AUC dependiente del tiempo, Brier IPCW e IPA, calibración (Aalen–Johansen), curva de decisión, sensibilidad/VPP/VPN en el umbral |
| Versiones | `registry.py`, `retrain.py` | v1, v2… con métricas; recalibración, reentreno, **puerta de calidad**, promoción humana, vuelta atrás, deriva |
| App | `db.py`, `predict.py`, `app/app.py` | Pacientes (SQLite), visitas, nivel de alerta, ventana segura, máquina del tiempo, simulador "¿y si…?" |
| Explicación | `explain.py`, `narrator.py` | Plantillas es/ca para médico, paciente y familia; Gemini u Ollama con control de cifras |

## Datos

- **PRO-ACT** (principal): ✅ recibido de la organización. Para el equipo, en el repo **privado** `bitsxmarato-pegasus-data` (`python tools/setup_data.py --github`); **nunca en este repositorio**. Análisis descriptivo en [docs/11_datos_reales.md](docs/11_datos_reales.md).
- **Modelo definitivo para la demo** (entrenado con PRO-ACT, sin datos por visita): también en el repo privado. `python tools/install_model.py` lo baja, lo activa y recalcula los pacientes de la demo.
- **Pacientes reales para ver cómo aprende** (necesita PRO-ACT en `data/raw`): `python tools/seed_proact.py` añade 50 pacientes de la **prueba** del modelo (no los vio al entrenar) con su evolución completa. Salen en Pacientes › «Cerrados», no reciben avisos ni van a la agenda, nunca se envían a un LLM externo y son los únicos que usa «Cómo aprende» con el modelo de PRO-ACT (los sintéticos de la demo no cuentan). `--remove` los quita. La base de datos no se sube: ningún dato de PRO-ACT sale del ordenador.
- **VOC-ALS** (extra): voz de 102 personas con ELA y 51 controles. Analizado en [docs/12_voz_voc_als.md](docs/12_voz_voc_als.md): el cuestionario de voz detecta la afectación de la deglución (AUC 0,84).
- **Datos sintéticos** con el mismo formato (3.000 pacientes) en [`data/synthetic/`](data/synthetic/README.md), para desarrollar y para la demo pública.

Más detalle en [docs/03_datos.md](docs/03_datos.md).

## Las 6 preguntas del mentor (y nuestra respuesta)

El Dr. Caravaca (IDIBELL) pidió responderlas antes de entregar. Las iremos completando con resultados.

| Pregunta | Nuestra respuesta |
|---|---|
| 1. ¿Cuál es mi tiempo cero? | Cada **visita** del paciente (*landmark*): el momento en que el clínico tiene los datos |
| 2. ¿Quién falta en mis datos? | Pacientes que no entran a ensayos: mayores, más inicio bulbar, progresores rápidos y quien ya lleva sonda o VNI. Lo decimos como limitación |
| 3. ¿Cómo trato la censura y los riesgos competitivos? | Supervivencia con censura; **Cox por causa** + incidencia acumulada (**Aalen–Johansen**), con la **muerte como evento competidor** |
| 4. ¿Predigo una necesidad o una decisión? | Principal: **la decisión** (ítem 3 ≤ 1 / 5b, ítem 12 ≤ 3). Secundario: **la necesidad** (pérdida de peso ≥ 10 %, FVC < 50 %) |
| 5. ¿He partido por paciente y sin mirar al futuro? | Sí: partición por paciente, variables solo con datos pasados y **sin los ítems que definen el evento** (5a/5b para N, 12 para R) |
| 6. ¿Calibra, y servirá fuera de PRO-ACT? | Calibración por horizonte, validación dejando fuera ensayos y comparación con Lizio 2026 (cohorte de consulta). Fuera de PRO-ACT: pendiente de validar con datos de Bellvitge |

## ⚠️ Aviso

Prototipo de investigación hecho en 40 horas. **No es un producto sanitario ni sustituye el criterio clínico.** Antes de cualquier uso real habría que validarlo con datos de práctica clínica.

## Equipo

| Nombre | Rol |
|---|---|
| **Fabian** | 🧠 Modelo, evaluación y explicabilidad |
| **Pau** | 🧠 Modelo: validación de eventos y variables nuevas |
| **Marc** | 🖥️ Interfaz y producto |
| **Guillem** | 🖥️ Flujo clínico en la app: criterios de las guías, decisiones y textos |

Reparto del sábado: [docs/14_plan_sabado.md](docs/14_plan_sabado.md).

Hecho con ❤️ para **La Marató de 3Cat**. [Haz tu donativo](https://www.migranodearena.org/ca/repte/bitsxlamarato-2026)
