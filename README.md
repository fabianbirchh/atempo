# 🐴 PEGasus: llegar a tiempo a la gastrostomía en la ELA

> **bitsxLaMarató 2026**: hackathon por las enfermedades neurodegenerativas y neuromusculares (FIB · UPC, 11–13 de diciembre de 2026)
> **Reto:** *Menjar i respirar amb seguretat: quan és el moment de la gastrostomia en l'ELA?*, propuesto por el **IDIBELL** (Hospital de Bellvitge)

*PEG* = *Percutaneous Endoscopic Gastrostomy*, el tubo que permite alimentarse directamente al estómago. **PEGasus** quiere ayudar a que llegue **a tiempo**: ni tan pronto que no hiciera falta, ni tan tarde que sea peligroso.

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

Lo evaluamos con **métricas clínicas, no *accuracy***: discriminación (C-index, AUC a 3/6/12 meses), **calibración** y **utilidad clínica** (curva de decisión), priorizando la **sensibilidad** en el semáforo.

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

| Ellos | PEGasus |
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
│   └── 09_novedades_slack.md← 🆕 datos recibidos, sesgos que pide el mentor, línea base de Lizio
├── data/                    ← ⚠ los datos reales NUNCA se suben (ver data/README.md)
│   └── synthetic/           ← 3.000 pacientes sintéticos con formato PRO-ACT
├── src/pegasus/             ← código: datos → eventos → modelo → evaluación · BD · versiones/reentreno · predicción · explicación · narrador
├── app/app.py               ← la app del médico (Pacientes · Ficha · Nueva visita · Nuevo paciente · Modelo)
├── tests/                   ← test de eventos contra la "verdad" sintética
├── notebooks/               ← exploración y experimentos
├── tools/                   ← utilidades (generador de datos sintéticos)
└── reports/figures/         ← figuras para la demo
```

## Cómo ejecutarlo

> 🚧 En construcción durante la hackathon. Guía completa en [docs/07_guia_desarrollo.md](docs/07_guia_desarrollo.md).

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q                  # tests (se saltan hasta que se implementen los módulos)
streamlit run app/app.py   # interfaz
```

## Datos

- **PRO-ACT** (principal): ✅ recibido del IDIBELL tras registrarnos. **Los datos no se suben al repositorio ni se usan con asistentes de IA públicos**, porque así lo exigen sus condiciones.
- **VOC-ALS** (extra opcional): voz de personas con ELA (Synapse); hoja clínica y acústica recibida.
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
| | Datos y eventos |
| | Modelado y evaluación |
| | Interfaz y producto |
| | Clínica, comunicación y demo |

Hecho con ❤️ para **La Marató de 3Cat**. [Haz tu donativo](https://www.migranodearena.org/ca/repte/bitsxlamarato-2026)
