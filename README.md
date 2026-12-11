# 🐴 PEGasus: llegar a tiempo a la gastrostomía en la ELA

> **bitsxLaMarató 2026**: hackathon por las enfermedades neurodegenerativas y neuromusculares (FIB · UPC, 11–13 de diciembre de 2026)
> **Reto:** *Menjar i respirar amb seguretat: quan és el moment de la gastrostomia en l'ELA?*, propuesto por el **IDIBELL** (Hospital de Bellvitge)

*PEG* = *Percutaneous Endoscopic Gastrostomy*, el tubo que permite alimentarse directamente al estómago. **PEGasus** quiere ayudar a que llegue **a tiempo**: ni tan pronto que no hiciera falta, ni tan tarde que sea peligroso.

---

## El problema en una frase

En la ELA empeoran a la vez **la capacidad de tragar** y **la de respirar**. La gastrostomía es más segura **antes** de que la respiración se debilite. **Para cada paciente, en cada visita, ¿qué llegará antes y cuánto margen queda?**

## Nuestra respuesta

Una herramienta de **apoyo a la decisión**, no de decisión, que en cada visita:

1. Estima la probabilidad de **necesitar soporte nutricional** (N) y **ventilación no invasiva** (R) en los próximos 3, 6 y 12 meses.
2. Calcula **qué es más probable que llegue antes**, y por tanto **cuánto margen queda para una gastrostomía segura**: lo llamamos la **"ventana segura"**.
3. **Explica** qué factores pesan en ese paciente concreto.
4. **Se actualiza en cada visita** con toda la historia acumulada.
5. Lo muestra de dos formas: una **vista para el neurólogo** y una **vista para el paciente y la familia**, en lenguaje humano.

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

Los modelos publicados (p. ej. Lizio et al., 2026) usan **pocos pacientes**, hacen **una única predicción** y **no modelan juntas** nutrición y respiración. Nosotros:

| Ellos | PEGasus |
|---|---|
| Una predicción en un momento | **Predicción dinámica** que se recalcula en cada visita (*landmarking*) |
| Solo nutrición | **Nutrición vs. respiración vs. fallecimiento** como **riesgos competitivos** |
| Cohortes pequeñas | Miles de pacientes de PRO-ACT |
| Validación interna | **Validación dejando fuera ensayos enteros** + **calibración** |
| Número para el médico | **Explicación por paciente** + **vista para paciente y familia** |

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
│   └── 07_guia_desarrollo.md← 👈 EMPEZAD AQUÍ: puesta en marcha, mapa del código, orden de tareas
├── data/                    ← ⚠ los datos reales NUNCA se suben (ver data/README.md)
│   └── synthetic/           ← 3.000 pacientes sintéticos con formato PRO-ACT
├── src/pegasus/             ← código: load → events → features → models → evaluate, viz
├── app/app.py               ← interfaz (Streamlit, 3 vistas)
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

- **PRO-ACT** (principal): acceso con registro individual. **Los datos no se suben al repositorio ni se usan con asistentes de IA públicos**, porque así lo exigen sus condiciones.
- **VOC-ALS** (extra opcional): voz de personas con ELA (Synapse).
- **Datos sintéticos** con el mismo formato (3.000 pacientes) en [`data/synthetic/`](data/synthetic/README.md), para desarrollar y para la demo pública.

Más detalle en [docs/03_datos.md](docs/03_datos.md).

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
