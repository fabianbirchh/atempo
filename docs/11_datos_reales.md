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

Usadas después: analíticas (bicarbonato, cloro, albúmina y creatinina, en el modelo final; M10), efectos adversos (para validar los eventos, §4, y probar aspiración o neumonía previas como predictor; M34) y El Escorial (probado y descartado; M34). Sin usar: fuerza muscular, prensión, neurofilamentos (unos 4.000 análisis), brazo de tratamiento, medicación y antecedentes familiares.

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
| **N** (sonda: ítem 3 ≤ 1 o ítem 5b) alguna vez | 2.050 · 456 ya en la primera visita · **1.594 nuevos** durante el seguimiento |
| **R** (VNI: ítem 12 ≤ 3), solo en los 6.144 con escala revisada | 1.810 · 317 ya en la primera visita · **1.493 nuevos** |
| **Ambos nuevos** | 555 → **la respiración llega antes en 250**, la deglución en 150 y los dos el mismo día en 155 |
| Qué ocurre primero | ninguno 5.034 · N 1.535 · R 1.389 · los dos a la vez 187 · fallecimiento 1.276 |
| "Necesidad" (secundarios) | pérdida de peso ≥ 10 %: 1.996 · FVC < 50 %: 2.807 |

**Lo más importante para el reto:** entre quienes acaban necesitando las dos cosas, **la respiración se adelanta a la deglución más a menudo** (250 frente a 150). Ese es el escenario en el que la gastrostomía hay que plantearla antes de que la deglución "lo pida".

**¿Se parecen nuestros eventos a los procedimientos reales? (#32)** Cruzamos N con las 278 gastrostomías con fecha de la tabla de acontecimientos adversos ([reports/validacion_eventos.md](../reports/validacion_eventos.md)): la regla detecta el **84 %**, el 70 % en la misma visita (desfase mediano +0,6 meses, porque el ítem 5b la recoge en la visita siguiente). El **95 %** se pusieron cuando aún comían por boca (ítem 3 ≥ 2), así que N refleja la decisión clínica, no solo la necesidad. Y el **51 %** se pusieron con la FVC < 50 % (n = 263): tarde según las guías, que es justo el problema del reto. Para R, el ítem 12 ≤ 3 detecta el 57 % de los 344 fallos respiratorios registrados con escala revisada.

## 5. Dataset para el modelo (landmarks)

- 83.614 visitas como puntos de predicción, construidas en 15 s (cifras con la regla de confirmación, decisión 9).
- **N:** 68.825 visitas en riesgo (8.634 pacientes) → 8.834 con evento y 6.464 con fallecimiento antes.
- **R:** 40.950 visitas en riesgo (5.539 pacientes) → 8.177 con evento y 2.677 con fallecimiento antes.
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
| 9 | **Regla de confirmación**: un criterio (ítem 3 ≤ 1 o 5b, ítem 12 ≤ 3, FVC < 50 %, pérdida de peso ≥ 10 %) solo cuenta como evento si **se mantiene en la siguiente medición** (o es la última) | La revisión a mano (§7) encontró eventos falsos por un valor aislado: un «5b» que desaparece en la visita siguiente, o una FVC de 17 % entre dos de ~70 % | Cambia 130 pacientes en N (80 eliminados, 50 retrasados; mediana de retraso 0) y 113 en R. Se puede desactivar con `PEGASUS_EVENT_CONFIRM=0` para comparar |

## 7. Revisión de pacientes (paso 1.6, 11/12)

La organización pide **revisar y comprobar** los resultados. Lo hicimos en dos niveles.

### Comprobaciones sobre todo el dataset

| Comprobación | Resultado | Valoración |
|---|---|---|
| Total ALSFRS-R de PRO-ACT frente a la suma de ítems | Coincide en el **99,9 %** de 53.692 visitas | ✅ los ítems se leen bien |
| Fallecimiento antes de la última visita | 0 pacientes | ✅ fechas coherentes |
| ¿El evento N se mantiene después? | Sí en el 93 % de las visitas posteriores; 11 % de pacientes vuelve a ítem 3 ≥ 2 sin 5b alguna vez | ✅ con algo de ruido entre evaluadores |
| ¿El evento R se mantiene después? | Sí en el 92 %; 15 % vuelve a ítem 12 = 4 alguna vez | ✅ (la VNI se puede retirar o no tolerar) |
| N disparado **solo por 5b** (deglución aún ≥ 2) | 570 pacientes; en 191 el 5b **desaparece** después | ⚠️ algunos son PEG preventivas reales, otros errores de registro → **decisión 9** |
| Saltos de FVC > 30 puntos entre mediciones | 1.600 de 73.017 (2,2 %), en todas las fuentes | ⚠️ valores aislados → **decisión 9** |
| Mejoras ≥ 8 puntos en el total entre visitas | 168 visitas (161 pacientes) | ℹ️ ruido; no afecta a los eventos |
| Filas duplicadas (mismo paciente y día) | 68 | ℹ️ se quedan las del mismo día una vez |

### Revisión a mano de 8 pacientes de perfiles distintos

Se eligieron al azar dentro de cada perfil. Las tablas por visita están en `reports/revision_pacientes_raw.md` (**solo local**, no se sube).

| Perfil | Qué se ve | ¿Cuadra? |
|---|---|---|
| A · Inicio bulbar, sonda por deglución | Habla perdida desde el inicio, deglución 2 durante 11 meses y cae a 1; la VNI llega un mes antes | ✅ |
| B · «5b» con deglución normal | Un único 5b en el mes 2 que desaparece; la deglución cae de verdad en el mes 9, ya con 5b estable | ❌ → ✅ con la decisión 9 (sonda: mes 2,1 → 9,0) |
| C · La respiración llega antes | FVC baja al 41 % en el mes 4, VNI en el mes 6, sonda en el mes 15 | ✅ caso ideal para la demo |
| D · Deglución antes que respiración | La "sonda" del mes 1 era un 5b aislado; en realidad la VNI llega primero (mes 4,6) | ❌ → ✅ con la decisión 9 (pasa a "R primero") |
| E · Estable | Sin eventos en 13 meses; FVC muy alta (124-159 %), probablemente de otra fuente | ✅ eventos; ℹ️ FVC alta |
| F · Fallece sin eventos (escala antigua) | Deglución 2-3, FVC 35-42 %, fallece en el mes 12 sin VNI detectable | ✅ (sin ítem 12 no se puede ver la VNI: limitación conocida) |
| G · Escala antigua con sonda | Deglución 0 y 5b desde el mes 2, FVC cae al 35 % | ✅ |
| H · Capacidad vital por SVC | Una FVC de 17 % aislada en el mes 3 (antes y después ~70 %) | ❌ → ✅ con la decisión 9 (FVC < 50 %: mes 3,3 → 7,1) |

**Conclusión:** la carga y la definición de eventos son correctas. El único problema eran **valores aislados**; la regla de confirmación los corrige sin cambiar los casos buenos.

## 8. Pendiente

- [ ] Al entrenar (paso 5.5), ejecutar también la sensibilidad de R (decisión 1) y comparar.
