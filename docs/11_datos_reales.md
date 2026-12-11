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

## 6. Decisiones tomadas (11/12)

Cada decisión va con su comprobación en los datos y, cuando hay duda, con un **análisis de sensibilidad**. Así, si el jurado o el IDIBELL prefieren otra opción, podemos enseñar que el resultado se sostiene o cuánto cambia.

| # | Decisión | Por qué | Comprobación o sensibilidad |
|---|---|---|---|
| 1 | **R = ítem 12 ≤ 3** (ya usa VNI), solo en pacientes con **escala revisada** (6.144) | Es la definición que propuso el IDIBELL. En la escala antigua no existe el ítem 12 | **Sensibilidad:** `python tools/train.py --data raw --r-def item12_or_fvc` → R = ítem 12 ≤ 3 **o** FVC < 50 %. Así entran también los pacientes con escala antigua: 9.417 definibles y 4.014 con R. En la escala revisada, ambos criterios coinciden en el tiempo (mediana de 0 días de diferencia en 841 pacientes con los dos) |
| 2 | **FVC en litros → %** con el teórico del paciente o **Crapo 1981 × 0,96**. **SVC** si no hay FVC | Sin esto perdemos dos tercios de los pacientes con capacidad vital (de 10.393 a 3.534) | Crapo × 0,96 frente al teórico de PRO-ACT: correlación 0,93 en 1.743 pacientes. Las medianas por fuente son coherentes (73-85 %). La columna `vc_source` permite repetir el análisis solo con el % original |
| 3 | **«Limb and Bulbar» cuenta como inicio bulbar** | Hay afectación bulbar desde el inicio, que es lo que importa para la deglución | Son 34 pacientes (0,4 %): no cambia los resultados |
| 4 | **Ventana segura**: meses hasta que el riesgo de VNI llega al **25 %** | Es un **supuesto clínico**, no un resultado del modelo. La PEG es más segura con buena función respiratoria (en las guías se suele citar FVC > 50 %) | **Ajustable en la app** (barra lateral, 10-50 %). Se presenta así: "valor por defecto, a fijar con el equipo clínico" |
| 5 | **Fallecidos sin fecha** (80 de 2.426, 3 %): se tratan como **censurados** en la última visita | No sabemos cuándo murieron. Inventar una fecha sería peor | Afecta a un 3 % de las muertes. Se menciona como limitación |
| 6 | **Ítem 3 con medios puntos** (94 visitas): se dejan tal cual. N es ítem 3 ≤ 1, así que 1,5 no cuenta | Probablemente son promedios de dos evaluadores. Redondear inventaría precisión | Solo 4 visitas con 1,5 |
| 7 | **Visitas con día negativo** (378 de cribado, en 318 pacientes): se mantienen | Son visitas reales antes de la aleatorización. El eje es relativo | — |
| 8 | **El evento ocurre en la visita en que se detecta** (es una cota superior: pudo pasar entre visitas) | Las visitas son mensuales (mediana 1,0 mes), así que el error es como mucho de 1 mes | Es la censura por intervalo que señaló el mentor: lo decimos como limitación |

## 7. Pendiente

- [ ] Revisar a mano 5-10 pacientes (trayectoria y eventos detectados) para comprobar que todo cuadra, como pide la organización (paso 1.6).
- [ ] Al entrenar (paso 5.5), ejecutar también la sensibilidad de R (decisión 1) y comparar.
