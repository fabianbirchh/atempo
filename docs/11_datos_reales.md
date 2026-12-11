# 11 · Los datos reales (PRO-ACT): qué hay y cómo están

Export `2026_07_28_PROACT_ALL_FORMS`, recibido del IDIBELL por Slack. Analizado el 11/12 con IA, con autorización de la organización: *"Podéis utilizar IA para analizar los datos sin ningún problema, siempre que reviséis los resultados y comprobéis que sean correctos."*

Aquí solo hay **cifras agregadas**. Los datos están en `data/raw/` (local) y no se suben nunca.

## 1. Qué contiene el zip

17 tablas `F_PROACT_*.csv` (224 MB). Usamos 8 de ellas:

| Tabla | Filas | Pacientes | Para qué |
|---|---|---|---|
| ALSFRS | 85.096 | 9.751 | Escala por visita: **eventos N y R** y variables |
| FVC | 50.259 | 9.428 | Capacidad vital forzada |
| SVC | 34.411 | 5.054 | Capacidad vital lenta (si no hay FVC) |
| VITALSIGNS | 91.056 | | Peso y talla |
| DEMOGRAPHICS | 13.717 | 13.717 | Edad y sexo |
| ALSHISTORY | 14.898 | 12.233 | Inicio bulbar o espinal, fechas de inicio y diagnóstico |
| DEATHDATA | 5.509 | | Fallecimiento y día |
| RILUZOLE | 11.216 | | Riluzol |

Sin usar por ahora: analíticas (149 MB), fuerza muscular, prensión, neurofilamentos (unos 4.000 análisis), brazo de tratamiento, El Escorial, efectos adversos, medicación y antecedentes familiares.

## 2. Problemas encontrados y cómo los resolvemos

| Problema | Solución en `load.py` |
|---|---|
| **El 60 % de las FVC vienen solo en litros**, sin % del teórico. Con solo el % nos quedaban 3.534 pacientes | 1) litros ÷ teórico del paciente (`subject_normal`). 2) Si falta, teórico de **Crapo 1981 × 0,96**, ajustado a PRO-ACT: correlación 0,93 con `subject_normal` en 1.743 pacientes. 3) Si no hay ninguna FVC, **SVC**. Ahora hay capacidad vital en **10.393 pacientes** (8.632 con ALSFRS). La columna `vc_source` dice de dónde sale cada valor |
| **Inicio bulbar o espinal repartido**: texto en el 42 % de las filas y columnas sí/no en el resto | Se leen las dos fuentes. Ahora se conoce en el 95 % de los pacientes con ALSFRS. "Limb and Bulbar" cuenta como bulbar |
| Variantes de texto (`Male`/`male`, `?` en el ítem 12, ítems con medios puntos) | Se normalizan. Los valores no numéricos pasan a vacío |
| Días negativos (385 visitas de cribado) y seguimientos hasta unos 70 meses | Se mantienen: el eje es relativo a la entrada en el ensayo |
| **Escala antigua** (sin ítems 10-12) en el 35 % de los pacientes | En esos pacientes **R no se puede definir**: no hay ítem 12. Sirven para N |
| Riluzol desconocido en el 27 % y fecha de diagnóstico en el 31 % | Variables con imputación y LASSO decide si aportan |

## 3. Los pacientes (9.421 con ALSFRS utilizable)

| | Valor |
|---|---|
| Visitas | 83.614 · **9 por paciente** (RIC 6-12) · una al mes aprox. |
| Seguimiento | **10 meses** de mediana (RIC 6-14) · p90 18 meses |
| Edad | 56 ± 11 años · 63 % hombres |
| Inicio bulbar | **21 %** (en la clínica suele ser un 30 %: los ensayos seleccionan) |
| Tiempo desde los síntomas | 18 meses de mediana al entrar |
| ALSFRS-R inicial | 36,7 ± 6,3 sobre 48 |
| Ítem 3 (deglución) inicial | 61 % normal (4) · 28 % = 3 · 9 % = 2 · **2 % ≤ 1** |
| Fallecidos durante el seguimiento | 26 % |
| Riluzol | 81 % (de los conocidos) |

## 4. Los eventos

| | Pacientes |
|---|---|
| **N** (sonda: ítem 3 ≤ 1 o ítem 5b) alguna vez | 2.130 · 482 ya en la primera visita · **1.648 nuevos** durante el seguimiento |
| **R** (VNI: ítem 12 ≤ 3), solo en los 6.144 con escala revisada | 1.867 · 334 ya en la primera visita · **1.533 nuevos** |
| **Ambos nuevos** | 580 → **la respiración llega antes en 267**, la deglución en 156 y los dos el mismo día en 157 |
| Qué ocurre primero | ninguno 4.957 · N 1.582 · R 1.429 · los dos a la vez 194 · fallecimiento 1.259 |
| "Necesidad" (secundarios) | pérdida de peso ≥ 10 %: 2.154 · FVC < 50 %: 2.988 |

**Lo más importante para el reto:** entre quienes acaban necesitando las dos cosas, **la respiración se adelanta a la deglución más a menudo** (267 frente a 156). Ese es el escenario en el que la gastrostomía hay que plantearla antes de que la deglución "lo pida".

## 5. Dataset para el modelo (landmarks)

- 83.614 visitas como puntos de predicción, construidas en 15 s.
- **N:** 68.296 visitas en riesgo (8.608 pacientes) → 9.037 con evento en 12 meses y 6.402 con fallecimiento antes.
- **R:** 40.557 visitas en riesgo (5.522 pacientes) → 8.313 con evento y 2.617 con fallecimiento antes.
- Variables con más vacíos: ortopnea y pendiente respiratoria (36 %, escala antigua), IMC (34 %), pendiente de peso (33 %), pendiente de FVC (31 %), retraso diagnóstico (31 %). FVC actual: 13 %.

## 6. Pendiente de revisar con el equipo (paso 1-2 de la hoja de ruta)

- [ ] ¿Damos por buena la conversión de litros a % con Crapo × 0,96? ¿Y usar la SVC cuando no hay FVC?
- [ ] ¿"Limb and Bulbar" cuenta como inicio bulbar?
- [ ] Contar la R solo en pacientes con escala revisada: ¿lo aceptamos o pedimos al IDIBELL otra definición para la escala antigua?
- [ ] Revisar a mano 5-10 pacientes (trayectoria y eventos detectados) para comprobar que todo cuadra, como pide la organización.
