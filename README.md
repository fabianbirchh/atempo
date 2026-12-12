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

1. Estima la probabilidad de **necesitar soporte nutricional** (N) y **ventilación no invasiva** (R) en los próximos 3, 6 y 12 meses, con la **muerte como riesgo competitivo**.
2. Calcula **qué es más probable que llegue antes**, y por tanto **cuánto margen queda para una gastrostomía segura**: lo llamamos la **"ventana segura"**.
3. Da un **nivel de alerta** (plantear la gastrostomía · vigilar de cerca · estable) con umbrales que salen de una fórmula de teoría de la decisión, y lo pone al lado de los **criterios de las guías** calculados sin el modelo (**doble llave**).
4. **Explica** qué factores pesan en ese paciente concreto (Cox con LASSO: pocas variables, hazard ratios con intervalo de confianza), qué ha cambiado desde la visita anterior, cuánto fiarse y «pacientes como este».
5. Un **narrador LLM** (Gemini, local con Ollama, o plantillas) lo **redacta** para el **médico**, el **paciente** o la **familia**. *El LLM no sabe nada de medicina ni decide nada: solo pone en palabras lo que el modelo ha calculado, y si escribe una cifra que no está en la salida del modelo, se descarta.*
6. Registra **lo que se decide con la persona** y lo respeta: no insiste salvo que la situación empeore.
7. **Es adaptativo** 🔄:
   - la predicción de cada paciente **se actualiza en cada visita**;
   - el modelo **se recalibra** con los pacientes del propio hospital;
   - **se reentrena** cuando se conocen resultados nuevos, con **versiones** y una **puerta de calidad**: la versión nueva solo sustituye a la vigente si no empeora, y lo aprueba un humano.

Lo evaluamos con **métricas clínicas, no *accuracy***: discriminación (C-index, AUC a 3/6/12 meses), **calibración** y **utilidad clínica** (curva de decisión), priorizando la **sensibilidad** en el nivel de alerta.

```
📅 Agenda ─► 📋 Pacientes ─► 🧑‍⚕️ Ficha: recomendación + por qué + guías + decisión + pronóstico + explicación
                                ▲
➕ Nueva visita ────────────────┘ (ALSFRS-R, FVC, peso) → el modelo recalcula al momento y cita la próxima revisión
🧠 Modelo: comparaciones, umbrales, calibración, equidad, "cómo aprende" (recalibrar, reentrenar, promover)
♡ Paciente y familia: su situación sin cifras (salvo que las pida), preguntas, calendario y hoja para casa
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
| Validación interna | **1.885 pacientes apartados** + **calibración** + **Lizio 2026 en las mismas visitas** + **aviso a tiempo paciente a paciente** + robustez entre épocas de ensayos |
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
│   ├── 15_decisiones_modelo.md ← 🧠 las 37 decisiones del modelo, cómo se midieron y qué salió
│   ├── 16_identidad.md      ← marca, colores y tono
│   ├── 17_interfaces_app.md ← las dos interfaces y el recorrido de la consulta
│   ├── 18_modelo_explicado.md  ← 📖 el modelo explicado en lenguaje claro (empieza por aquí)
│   └── 19_devpost.md        ← texto para Devpost
├── paper/                   ← 📄 paper (6 páginas, LaTeX + PDF), revisado por clínicos
├── presentacion/            ← 🎤 diapositivas (HTML, en catalán) y guion
├── data/                    ← ⚠ los datos reales NUNCA se suben (ver data/README.md)
│   └── synthetic/           ← 3.000 pacientes sintéticos con formato PRO-ACT
├── src/pegasus/             ← código: datos → eventos → modelo → evaluación · BD · versiones/reentreno · predicción · explicación · narrador
├── app/                     ← la app: app.py (equipo clínico), vista_paciente.py (paciente), agenda.py, acceso.py, ui.py
├── tests/                   ← 58 tests: eventos, sin fugas, probabilidades válidas, cono FVC, guías, decisiones, agenda y app
├── notebooks/               ← exploración y experimentos
├── tools/                   ← train.py (entrenar), check_data.py (comprobar datos), analyze_voc.py (voz), generador sintético
└── reports/                 ← resultados agregados del entrenamiento (resultados_synthetic.md)
```

## 📍 Resultado final (13/12)

**Prueba con 1.885 pacientes de PRO-ACT que el modelo no vio al entrenar** ([informe](reports/modelo_final_proact.md), [paper](paper/atempo_paper.pdf)):

| | Sonda | VNI |
|---|---|---|
| C-index (IC 95 %) | **0,882** (0,868-0,894) | **0,787** (0,769-0,808) |
| Modelo publicado (Lizio 2026), mismas visitas | 0,859 → **+0,023** (0,014-0,032) | — |
| Regla sencilla (ΔFS + inicio bulbar) | 0,773 | 0,695 |
| Gradient boosting / bosque aleatorio | 0,884 / 0,889 (el bosque, +0,007) | 0,767 / 0,786 |
| Riesgo medio a 6 meses: predicho / observado | 10,3 % / 10,2 % | 18,3 % / 15,1 % (sobrestima) |

- **Aviso a tiempo, paciente a paciente:** rojo + amarillo avisa al **78 %** de quienes necesitarán sonda al menos un mes antes y con la FVC ≥ 50 %, con una mediana de **6,3 meses** ([informe](reports/umbrales_a_tiempo_proact.md)).
- **El problema existe:** el **51 %** de las 263 gastrostomías registradas en PRO-ACT con FVC se hicieron con la FVC < 50 % ([informe](reports/validacion_eventos.md)).
- **Subgrupos:** C-index de sonda de 0,86 a 0,90 por sexo y edad; el inicio bulbar es el más difícil (0,78).
- **Límites:** datos de ensayos clínicos, eventos definidos con la escala y no con fechas de procedimiento, y una simulación retrospectiva, no un estudio de impacto ([docs/18 §8](docs/18_modelo_explicado.md#8--límites-lo-decimos-nosotros-antes-de-que-nos-lo-pregunten)).

Entregables: [app](app/), [paper](paper/atempo_paper.pdf), [diapositivas](presentacion/atempo_presentacion.html) y [guion](presentacion/guio.md), [texto de Devpost](docs/19_devpost.md).

## Cómo ejecutarlo

> 👣 **Vamos paso a paso:** [docs/10_paso_a_paso.md](docs/10_paso_a_paso.md) es la hoja de ruta (qué hacemos, dónde está y cuándo está hecho).

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q                          # 58 tests: eventos, sin fugas, probabilidades válidas, cono FVC, guías, app, narrador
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
| Variables | `features.py` | Candidatas por visita usando **solo el pasado** (landmarking): ΔFS, subescalas, deglución, disnea y ortopnea con sus pendientes, FVC, peso, IMC, King's y analíticas |
| Modelos | `models.py` | **Cox por causa + LASSO** (riesgos competitivos N/R/muerte) · línea base ΔFS · **Lizio 2026 AF-PM** |
| Evaluación | `evaluate.py` | C-index, AUC dependiente del tiempo, Brier IPCW e IPA, calibración (Aalen–Johansen), curva de decisión, sensibilidad/VPP/VPN en el umbral |
| Versiones | `registry.py`, `retrain.py` | v1, v2… con métricas; recalibración, reentreno, **puerta de calidad**, promoción humana, vuelta atrás, deriva |
| App | `db.py`, `predict.py`, `app/` | Agenda, pacientes (SQLite), visitas, nivel de alerta, ventana segura, línea de tiempo de visitas, simulador "¿y si…?", interfaz del paciente |
| Guías y decisión | `guidelines.py`, `decisions.py` | Doble llave con los criterios de las guías; la decisión con la persona y cuándo volver a avisar |
| Más explicación | `similar.py`, `fvc_cone.py`, `insights.py` | «Pacientes como este» (solo cifras agregadas), cono de la FVC, qué ha cambiado y cuánto fiarse |
| Explicación | `explain.py`, `narrator.py` | Plantillas es/ca para médico, paciente y familia; Gemini u Ollama con control de cifras |

## Datos

- **PRO-ACT** (principal): ✅ recibido de la organización. Para el equipo, en el repo **privado** `bitsxmarato-pegasus-data` (`python tools/setup_data.py --github`); **nunca en este repositorio**. Análisis descriptivo en [docs/11_datos_reales.md](docs/11_datos_reales.md).
- **Modelo definitivo para la demo** (entrenado con PRO-ACT, sin datos por visita): también en el repo privado. `python tools/install_model.py` lo baja, lo activa y recalcula los pacientes de la demo.
- **Pacientes reales para ver cómo aprende** (necesita PRO-ACT en `data/raw`): `python tools/seed_proact.py` añade 50 pacientes de la **prueba** del modelo (no los vio al entrenar) con su evolución completa. Salen en Pacientes › «Cerrados», no reciben avisos ni van a la agenda, nunca se envían a un LLM externo y son los únicos que usa «Cómo aprende» con el modelo de PRO-ACT (los sintéticos de la demo no cuentan). `--remove` los quita. La base de datos no se sube: ningún dato de PRO-ACT sale del ordenador.
- **VOC-ALS** (extra): voz de 102 personas con ELA y 51 controles. Analizado en [docs/12_voz_voc_als.md](docs/12_voz_voc_als.md): el cuestionario de voz detecta la afectación de la deglución (AUC 0,84).
- **Datos sintéticos** con el mismo formato (3.000 pacientes) en [`data/synthetic/`](data/synthetic/README.md), para desarrollar y para la demo pública.

Más detalle en [docs/03_datos.md](docs/03_datos.md).

## Las 6 preguntas del mentor (y nuestra respuesta)

El Dr. Caravaca (IDIBELL) pidió responderlas antes de entregar.

| Pregunta | Nuestra respuesta |
|---|---|
| 1. ¿Cuál es mi tiempo cero? | Cada **visita** del paciente (*landmark*): el momento en que el clínico tiene los datos |
| 2. ¿Quién falta en mis datos? | Pacientes que no entran a ensayos: mayores, más inicio bulbar, progresores rápidos y quien ya lleva sonda o VNI. Lo decimos como limitación |
| 3. ¿Cómo trato la censura y los riesgos competitivos? | Supervivencia con censura; **Cox por causa** + incidencia acumulada (**Aalen–Johansen**), con la **muerte como evento competidor** |
| 4. ¿Predigo una necesidad o una decisión? | Principal: **la decisión** (ítem 3 ≤ 1 / 5b, ítem 12 ≤ 3). Secundario: **la necesidad** (pérdida de peso ≥ 10 %, FVC < 50 %) |
| 5. ¿He partido por paciente y sin mirar al futuro? | Sí: partición por paciente, variables solo con datos pasados y **sin los ítems que definen el evento** (5a/5b para N, 12 para R) |
| 6. ¿Calibra, y servirá fuera de PRO-ACT? | En sonda, sí de media (predice 10,3 %, pasan 10,2 %; pendiente 1,15); en VNI sobrestima (18,3 % frente a 15,1 %). Entre épocas de ensayos ordena casi igual pero los números se desplazan, así que **fuera de PRO-ACT hay que recalibrar**: la app lo hace con los pacientes del hospital. Pendiente de validar con datos de la consulta (Bellvitge, Girona) |

## ⚠️ Aviso

Prototipo de investigación hecho en 40 horas. **No es un producto sanitario ni sustituye el criterio clínico.** Antes de cualquier uso real habría que validarlo con datos de práctica clínica.

## Equipo

| Nombre | Rol |
|---|---|
| **Fabian** | 🧠 Modelo, evaluación y explicabilidad |
| **Pau** | 🧠 Modelo: validación de eventos y variables nuevas |
| **Marc** | 🖥️ Interfaz y producto |
| **Guillem** | 🖥️ Flujo clínico en la app: interfaz del paciente, decisiones y textos |

Revisión clínica del paper: **Jaime Aboal** y **Virginia Piñol** (Hospital Universitari de Girona Doctor Josep Trueta). Reparto del sábado: [docs/14_plan_sabado.md](docs/14_plan_sabado.md).

Hecho con ❤️ para **La Marató de 3Cat**. [Haz tu donativo](https://www.migranodearena.org/ca/repte/bitsxlamarato-2026)
