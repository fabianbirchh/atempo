# 15 · Decisiones del modelo antes de entrenar con datos reales

> "Más inteligente" no es más complejo: es que el modelo aprenda **lo que importa clínicamente**, **sin hacer trampas** y **sin dejar de ser explicable**. Este documento fija qué cambiamos antes del primer entrenamiento con PRO-ACT, por qué, y cómo medimos si cada cambio ayuda.
>
> Estado: **implementado y lanzado en MareNostrum 5** (12/12). Todo se ejecuta de una vez con `tools/experiments.py` (ver [§ Cómo se ejecuta](#cómo-se-ejecuta)). Responsables: Fabian + Pau ([docs/14](14_plan_sabado.md)).
> Tareas: M1-M5 [#35](https://github.com/fabianbirchh/atempo/issues/35) · M6 [#36](https://github.com/fabianbirchh/atempo/issues/36) · M7-M8 [#37](https://github.com/fabianbirchh/atempo/issues/37) · M9 [#38](https://github.com/fabianbirchh/atempo/issues/38) · M10 [#33](https://github.com/fabianbirchh/atempo/issues/33) · M11 [#32](https://github.com/fabianbirchh/atempo/issues/32) · M12 [#30](https://github.com/fabianbirchh/atempo/issues/30)

## Punto de partida (lo que hay ahora)

| Pieza | Ahora | Código |
|---|---|---|
| Unidad de predicción | Cada visita (*landmarking*), solo con datos del pasado | `features.py` |
| Eventos | N, R y fallecimiento como riesgos que compiten, con la regla de confirmación | `events.py` |
| Modelo | Cox por causa con LASSO (`l1_ratio = 0,9`), reajuste con errores robustos agrupados por paciente | `models.py` |
| Fuerza del LASSO | La que da el C-index máximo en validación cruzada por pacientes | `models.choose_penalizer` |
| Seguimiento | **Ya se cortaba a 12 meses** desde cada visita (`config.MAX_FOLLOWUP_MONTHS = 12`) | `features.add_outcomes` |
| Peso de cada paciente | Proporcional a su número de visitas | — |
| Variables bulbares | Subescala bulbar (se quitaron los ítems 1 y 2 por colinealidad exacta) | `features.FEATURES` |
| Efectos | Lineales | — |
| Métricas | Sin intervalo de confianza | `evaluate.py` |

## Decisiones

### 🥇 Imprescindibles (antes del primer entrenamiento)

| # | Decisión | Por qué | Cómo |
|---|---|---|---|
| **M1** | ✅ **Ya estaba:** censura administrativa a 12 meses desde cada visita | Es la construcción estándar del *landmarking* (van Houwelingen 2007): desde cada visita *s* se mira hasta *s + w* y se censura ahí; limita el efecto de que los riesgos no sean proporcionales a largo plazo. Nuestro horizonte máximo de predicción es 12 m | Al revisar el código vimos que `add_outcomes` ya censuraba a 12 m. **No se cambia** (18 m alargaría el horizonte sin predecir más allá de 12) |
| **M2** | **Cada paciente pesa lo mismo** | Con una fila por visita, los pacientes de ensayos largos (20 visitas) dominan sobre los cortos (3). El modelo debe aprender de pacientes, no de visitas | Peso de cada fila = 1 / nº de visitas del paciente (`weights_col` en lifelines). Se mantienen los errores robustos por paciente |
| **M3** | **Ítems bulbares por separado: habla (1), salivación (2), deglución (3)** en lugar de la subescala | Clínicamente, **el habla y la saliva empeoran antes que la deglución**: son la señal temprana que buscamos. La suma esconde qué ítem cae | Quitar `bulbar` de `FEATURES` y añadir `q1`, `q2` (`q3` ya está). Así desaparece la colinealidad exacta (suma = partes). Igual para las pendientes |
| **M4** | **Efectos curvos en FVC, ΔFS, edad y meses de evolución** | Bajar la FVC de 90 a 80 no es lo mismo que de 60 a 50: cerca del 50 % cada punto pesa mucho más. Un efecto lineal no lo capta | *Splines* cúbicos restringidos con 3 nodos (percentiles 10, 50 y 90) en esas 4 variables. Se explica con la **curva del efecto** ("riesgo según la FVC"), no con un coeficiente |
| **M5** | **Elegir el modelo más sencillo que rinde igual** (regla de 1 error estándar) | Con el mismo rendimiento, menos variables = más estable, menos sobreajuste y más fácil de explicar | En `choose_penalizer`: entre las penalizaciones cuyo C-index medio está a ≤ 1 error estándar del mejor, la más fuerte. Rejilla más fina (`0,005-0,2`) y 5 pliegues |
| **M6** | **Métricas con intervalo de confianza** | Sin margen no podemos afirmar "Atempo supera a Lizio". Con un intervalo, sí (o no) | *Bootstrap* por pacientes (200 remuestreos) en el conjunto de prueba: C-index, AUC a 6 meses, Brier/IPA y pendiente de calibración, con IC 95 %. También la **diferencia** Atempo − Lizio con su IC |

### 💡 Nueva: «cuánto tiempo lleva así» (M13)

| # | Decisión | Por qué | Cómo |
|---|---|---|---|
| **M13** | **Variables de duración:** meses desde que la deglución empezó a fallar (ítem 3 < 4) y meses con FVC < 80 % | Dos pacientes con el mismo ítem 3 = 3 no están igual si uno lleva así 1 mes y otro 10. La escala es una foto; la duración añade la película. Es información que el clínico usa ("¿desde cuándo le cuesta tragar?") y que ningún modelo publicado de PEG usa | `features.patient_features`: solo con visitas ≤ la actual; 0 si nunca ha pasado. Entran como candidatas y el LASSO decide |

### ⚖️ Castigar más llegar tarde, sin estropear las probabilidades (M14)

| # | Decisión | Por qué | Cómo |
|---|---|---|---|
| **M14** | **El modelo se entrena "honesto"; el castigo a los fallos va en el umbral, como relación de daños explícita** | Si se entrena castigando más los fallos, las probabilidades dejan de ser reales (cuando diga 30 % ya no pasará en un 30 %), y el médico y el paciente deciden con esa cifra. La teoría de la decisión separa las dos cosas: estimar el riesgo y decidir con él (Pauker y Kassirer 1980; Vickers y Elkin 2006, curva de decisión). Un número que el clínico entiende ("llegar tarde es 4 veces peor") es más explicable que "sensibilidad ≥ 85 %" | Umbral = 1 / (1 + relación). **Por defecto 4 → 20 %**: llegar tarde (gastrostomía con FVC < 50 %, más riesgo en el procedimiento, desnutrición) frente a plantearla antes (una conversación y una valoración, poco daño). Ajustable en la barra lateral de la app (1-9). El informe da sensibilidad, especificidad, VPP, VPN y beneficio neto para 2, 3, 4, 6 y 9, y la regla antigua de sensibilidad ≥ 85 % como comprobación. `config.HARM_RATIO`, `config.THRESHOLD_RULE` |
| **M14b** (12/12, tras entrenar) | **Nivel de alerta con dos umbrales: el rojo para actuar y el amarillo para que no se escape nadie** | Con un solo umbral hay que elegir entre avisar a casi todos o tener pocas falsas alarmas. Cada color tiene ahora su misión y su método: el **rojo** por relación de daños (M14, 20 %) y el **amarillo** por sensibilidad mínima, el umbral más alto con el que rojo + amarillo detecta ≥ 90 % de quienes necesitarán sonda en 6 meses, **elegido en entrenamiento** (salió **9 %**). Al medirlo vimos que la regla «la respiración llega antes y la ventana se cierra en el año» ponía en amarillo el 41 % de las visitas por sí sola (en PRO-ACT la respiración llega antes en la mayoría): se quita del color y se queda en el texto de la ficha (#21); la ventana segura sigue contando | Prueba (v6): detecta al **94 %** (inicio espinal **90 %**, bulbar 98 %; antes el rojo solo: 71 % y 54 %), con el **60 % de las visitas en verde** (antes 32 %) y el 99 % de los verdes sin sonda a 6 meses. Los dos umbrales caen en la zona útil de la curva de decisión (2-40 %). `src/pegasus/semaforo.py`, `tools/semaforo.py`, `reports/semaforo_proact.md` |

### 🥈 Para saber si dejamos rendimiento sobre la mesa

| # | Decisión | Por qué | Cómo |
|---|---|---|---|
| **M7** | **Dos modelos retadores** (solo para comparar) | Si un modelo opaco y potente gana por poco, el nuestro está bien; si gana por mucho, nos falta algo (no linealidad, interacciones) | ✅ Implementado (#37): **gradient boosting** estilo XGBoost (HistGradientBoosting, «evento antes de 6 meses» con pesos IPCW; Vock et al. 2016) y **bosque aleatorio de supervivencia** (Ishwaran et al. 2008), por causa, con las mismas variables, partición y métricas, rejilla elegida dentro del entrenamiento e IC bootstrap de la diferencia con el Cox. `tools/challengers.py`, en MareNostrum. **No entran en la app** |
| **M15** | **Incertidumbre por paciente** | Una cifra sola («38 %») parece más segura de lo que es. La banda dice cuánto se fía el propio modelo | ✅ 50 modelos de Cox en remuestreos bootstrap por paciente (cada uno con su selección LASSO). Se guardan compactos (coeficientes y riesgo base, sin pacientes). En la ficha, banda 10-90 % alrededor de la curva. Sale también la **frecuencia con la que cada variable entra** (estabilidad de la selección) |
| **M16** | **Cono de la FVC** (#34) | La FVC < 50 % es lo que cierra la ventana segura. Proyectarla con su incertidumbre es la forma más intuitiva de verlo | ✅ Modelo lineal por paciente con Bayes empírico (efectos aleatorios): la pendiente se parece a la de pacientes con su ΔFS e inicio hasta que sus medidas dicen otra cosa. Validado en prueba: a 6 meses, error mediano **8,1 puntos** frente a 10,6 (suponer que no cambia) y 11,0 (su propia recta); cobertura del cono 80 % = 84 %; **AUC 0,86** para anticipar FVC < 50 %. [Informe](../reports/cono_fvc_proact.md) |
| **M8** | **Prueba de robustez «entre épocas»** | PRO-ACT no trae el ensayo de cada paciente, pero la escala antigua y la revisada separan ensayos de épocas distintas. Es lo más parecido a validar en otro hospital | Entrenar con pacientes de escala revisada → probar en los de escala antigua (solo N, porque R no es definible en la antigua), y al revés |
| **M9** | **Dos interacciones con sentido clínico** (solo si M1-M5 van bien) | La FVC al 70 % cayendo rápido es peor que al 70 % estable; la deglución pesa distinto si el inicio fue bulbar | `fvc_last × fvc_slope` y `bulbar_onset × q3`. Entran solo si mejoran en prueba |

### 🥉 Ampliaciones de Pau (mismo método)

| # | Decisión | Tarea |
|---|---|---|
| **M10** | ✅ Implementado (Fabian, para lanzarlo todo de una vez; Pau lo revisa). Analíticas: **bicarbonato** y **cloro** (la hipoventilación retiene CO₂; el riñón compensa subiendo el bicarbonato y bajando el cloro), **albúmina** (nutrición), **creatinina** (masa muscular). Último valor en los 6 meses previos a la visita + indicador de "sin analítica". Unidades unificadas (creatinina mg/dL → µmol/L, CO₂ total = bicarbonato) y valores imposibles fuera. El Escorial queda para Pau | [#33](https://github.com/fabianbirchh/atempo/issues/33) |
| **M11** | ✅ Hecho: fechas reales de gastrostomía y de fallo respiratorio para **validar** los eventos (no para entrenar). Resultado en [reports/validacion_eventos.md](../reports/validacion_eventos.md): de 278 gastrostomías reales durante el seguimiento, nuestra regla detecta el **84 %**, el **70 % en la misma visita**; el **95 %** se hicieron cuando el paciente aún comía por boca (ítem 3 ≥ 2) y el **51 % con FVC < 50 %** (tarde según las guías). `tools/validate_events.py` | [#32](https://github.com/fabianbirchh/atempo/issues/32) |
| **M12** | Rendimiento por subgrupos (sexo, edad, inicio) | [#30](https://github.com/fabianbirchh/atempo/issues/30) |

### 🔧 Ajustes tras revisar el modelo final (v6)

| # | Decisión | Por qué | Resultado en prueba |
|---|---|---|---|
| **M17** | **Quitar el indicador «sin analítica reciente»** | El modelo aprendió que no tener analítica **baja** el riesgo de VNI (HR 0,77): una huella de cómo recogía analíticas cada ensayo. En la consulta faltarán a menudo y el modelo infravaloraría el riesgo de forma sistemática. **Un dato que falta no puede bajar el riesgo**: sin analítica se usa el valor típico | VNI igual o algo mejor (C 0,784 → 0,785; IPA 0,130 → 0,133); sonda sin cambios |
| **M18** | **Recalibración con predicciones fuera de pliegue** (solo si la pendiente se aleja de 1 más de 0,1) | El modelo era algo tímido en los extremos (pendiente > 1). Se estima con validación cruzada dentro del entrenamiento (sin mirar la prueba) y se aplica al evento que lo necesita: sonda (1,13) sí, VNI (1,10) no | Sonda: pendiente a 6 m 1,29 → 1,14 y a 12 m 1,16 → 1,02; IPA 0,271 → 0,276 (6 m) y 0,326 → 0,377 (12 m); sensibilidad en el umbral del 20 % 63 % → **69 %**. *Transparencia: también miramos en prueba la recalibración de VNI y no habría ayudado; la regla de 0,1 ya la dejaba fuera* |

### 🔬 Validación de lo que enseña la ficha (v6) · [informe](../reports/validacion_modelo_proact.md)

| # | Qué se comprueba | Resultado | Qué hemos hecho |
|---|---|---|---|
| **M19** | **«Si aparece uno de los dos, ¿cuál antes?»** (#21), en 1.802 visitas de prueba con sonda o VNI en 12 meses | Discrimina bien: **AUC 0,871** (0,852-0,885), acierta en el 78 %. Pero era tímido (pendiente 1,44): cuando decía «respiración, 79 de cada 100», pasaba en 86 | **M20:** recalibración fuera de pliegue (pendiente en entrenamiento 1,21 > 1,1 → se aplica). En prueba, pendiente 1,44 → **1,20**; «respiración» dice 83 y pasa en 84; «deglución» dice 78 y pasa en 81 |
| **M21** | **Explicaciones fieles** (#22): ¿los 3 factores de la ficha explican el riesgo del paciente? | Sonda: R² **0,89**, mismo sentido que el riesgo total en el 95 %. VNI: R² 0,79, 85 %. Se colaba «escala antigua» como factor principal en el 8 % (un ajuste por la fuente de los datos, no del paciente) | «Escala antigua» ya no se enseña como factor |
| **M21b** | **Explicaciones estables**: factor principal en los 50 modelos bootstrap | Mediana: el mismo factor en el **94 %** (sonda) y el **84 %** (VNI) de los modelos. Para 2 de cada 3 pacientes es el mismo en ≥ 80 %; en el resto compiten dos factores casi empatados (p. ej. subescala bulbar e ítem de deglución) | Limitación documentada: la ficha enseña 3 factores, no solo 1, por eso |
| **M8** | **Robustez entre épocas**: entrenar con ensayos de la escala revisada y probar en los de la antigua (y al revés); solo sonda | **Ordenar, aguanta:** C-index 0,886 (frente a 0,891 del modelo con todo) y 0,860 (frente a 0,877). **La calibración no:** el riesgo base cambia entre épocas (predice 12 %, pasan 8 %) | Es justo lo que pasará en otro hospital: **el modelo ordena bien fuera de su población, pero hay que recalibrarlo con los datos locales** (nivel 2 del reentrenamiento, ya en la app) |
| **M22** | **Momento de la enfermedad** (¿es útil en cada visita?) | Sonda estable: 0,87 en la 1.ª visita, 0,89 a 0,5-12 meses, 0,85 a 12-24; igual de 0 a > 36 meses desde el inicio. VNI: 0,74 en la 1.ª visita, 0,80 a 0,5-12 meses, más baja después de 12-24 meses (0,66). Dentro de FVC < 50 % ordena peor (sonda 0,77, VNI 0,61): rango estrecho, casi todos están ya en riesgo | Se cuenta tal cual: **el valor está en las visitas tempranas e intermedias**, cuando aún se puede adelantar la decisión |

### Modelo v7 (activo)

| # | Decisión | Por qué | Resultado en prueba |
|---|---|---|---|
| **M23** | **Quitar también «sin peso reciente»** | En el modelo de VNI bajaba el riesgo (HR 0,88; entraba en solo el 42 % de los modelos bootstrap). Misma regla que M17: un dato que falta no puede bajar el riesgo. Solo se mantiene «sin FVC reciente», que lo **sube** (HR 1,19: suele faltar en quien ya no puede soplar) | VNI: C 0,785 → **0,787**, IPA 0,133 → **0,137**; sonda igual. IC recalculados para v7 en [modelo_final_proact.md](../reports/modelo_final_proact.md) |

Efectos en unidades clínicas (×riesgo por 10 puntos de FVC, 1 punto de deglución…), con su peso y su estabilidad: [efectos_clinicos_proact.md](../reports/efectos_clinicos_proact.md). Explicación para todo el mundo: [18_modelo_explicado.md](18_modelo_explicado.md).

### Modelo v8 (definitivo): umbrales y últimas pruebas

| # | Decisión | Por qué | Resultado |
|---|---|---|---|
| **M24** | **Probar elastic net** (l1_ratio 0,7 y 0,5 frente a 0,9) | Con variables parecidas (subescala bulbar e ítem de deglución) LASSO elige una u otra; el elastic net las reparte y podría dar explicaciones más estables | Validación cruzada en el entrenamiento: +0,001 de C-index y +1 punto de estabilidad de la explicación, con 3-4 variables más. **No llega al criterio para quedarse** → seguimos con 0,9 ([informe](../reports/experimentos_extra_proact.md)) |
| **M25** | **Recalibración con pesos IPCW** y opción de corregir solo el «nivel» | La recalibración anterior ignoraba a los pacientes censurados antes de 6 meses (más sanos): subía de más el riesgo medio (sonda: predecía 11,5 % y pasaban 10,2 %). Con IPCW cada visita pesa lo que representa, como en el Brier. Regla fijada antes de mirar la prueba: pendiente si se aleja de 1 más de 0,1; si no, solo el nivel si el riesgo medio se desvía > 10 % | Fuera de pliegue: sonda pendiente 1,12 → se corrige; VNI 1,12 → **ahora también se corrige**; el riesgo medio ya cuadraba (10,3 % frente a 9,9 %; 17,9 % frente a 17,3 %) |
| **M26** | **Umbrales con fórmula y comprobados con datos** ([informe](../reports/umbrales_proact.md)) | Teoría de la decisión: avisar compensa si `p ≥ 1 / (1 + beneficio/daño)`. Se comparan con Youden, sensibilidad ≥ 90 % y el rango útil de la curva de decisión, todos elegidos fuera de pliegue en el entrenamiento | **Sonda rojo = 4:1 → 20 %** (decisión invasiva). **Sonda amarillo = 9:1 → 10 %**, que coincide con el equilibrio de Youden (9,5 %). **VNI = 6:1 → 14 %**: la acción (adelantar la evaluación respiratoria) es poco invasiva y llegar tarde resta supervivencia (Bourke 2006); coincide con Youden (15,5 %). Todos dentro del rango útil (2-56 % sonda, 2-48 % VNI) |

### 🔄 Cómo aprende con los datos del hospital (M27-M28)

| # | Decisión | Por qué |
|---|---|---|
| **M27** | **Sin profecía autocumplida**: para aprender, la sonda y la VNI se definen solo por **criterios clínicos** (escala, FVC). Si la intervención se hizo **antes** de cumplirlos, el paciente se **censura** en esa fecha | Si Atempo avisa y por eso se adelanta la gastrostomía, la fecha refleja nuestra decisión, no la necesidad. Aprender de ella haría que el modelo se diera la razón a sí mismo y avisara cada vez antes. Las fechas reales se siguen enseñando y sirven para comprobar |
| **M27b** | Se aprende de **todos** los pacientes con seguimiento, no solo de los que tuvieron eventos; ids sin choques con la base | Usar solo a los que tuvieron eventos inflaría el riesgo (antes pasaba) |
| **M28** | **Recalibración local** (nivel 2) con IPCW y la misma regla que el modelo, mínimo 30 pacientes con seguimiento y 10 con el evento; el «después» se mide con validación cruzada por paciente. **Reentreno** (nivel 3) con **la misma receta que el vigente** (variables, penalización, recalibración, umbrales, cono). **Puerta de calidad doble**: prueba de la base + 30 % de pacientes del hospital apartados. Todo con aprobación humana y vuelta atrás | Antes el reentreno usaba la receta básica (sin analíticas ni recalibración: el candidato sería peor) y la recalibración local no tenía botón. Con 40 pacientes de demo y 1 evento, recalibrar empeoraría (IPA −0,21): por eso el mínimo de eventos |
| **M37** | **Recalibrar solo si mejora** y **aprender solo de pacientes reales**. Probado con 50 pacientes de la prueba de PRO-ACT (11 con criterios de sonda, 12 de VNI): la regla pedía corregir la pendiente, pero medido con validación cruzada el IPA bajaba (sonda 0,27 → 0,26; VNI 0,03 → 0,00) | Con pocos pacientes, la corrección se ajusta al ruido. Y los pacientes sintéticos de la demo, mezclados con un modelo real, enseñarían una enfermedad inventada. Ahora una corrección que empeora no se ofrece («no hace falta tocar nada») y, con un modelo real, los sintéticos no cuentan. Es lo esperable: estos pacientes vienen de la misma población que el entrenamiento; el ajuste local cobra sentido en otro hospital (M8) |

Recalibrar **no necesita PRO-ACT** (solo los datos del hospital) y no cambia ni el orden de los pacientes ni las explicaciones: es el primer paso realista en un hospital. Reentrenar sí necesita PRO-ACT en ese ordenador (licencia personal).

### 💡 Ideas de Pau (M29-M36): variables nuevas y umbrales «a tiempo» · [variables](../reports/ideas_nuevas_proact.md) · [umbrales](../reports/umbrales_a_tiempo_proact.md)

Siete variables que aún no se habían probado, con **la misma regla** de siempre (validación cruzada por paciente solo en
entrenamiento; ganar ≥ 0,003 de C o ≥ 0,005 de IPA sin perder en el otro evento), y los umbrales medidos **por paciente**
con lo que pide el reto: que el aviso llegue **con la FVC ≥ 50 %**.

| # | Idea | Resultado | Decisión |
|---|---|---|---|
| **M29** | Constantes vitales (frecuencia respiratoria, pulso) | VNI +0,004 de C (EE 0,001) y +0,003 de IPA; sonda igual. Frecuencia respiratoria en el sentido esperado (HR 1,03 por rpm) | **Pasa el criterio, pero no se incorpora ahora**: la ganancia es diez veces menor que el intervalo del examen (±0,02), obligaría a pedir dos datos más en cada visita y a rehacer el modelo, las validaciones y la app la víspera de entregar. Primera candidata para la siguiente versión |
| **M30** | Capacidad vital lenta (SVC) | Solo el 30 % de las visitas la tienen; LASSO no la elige nunca | No |
| **M31** | Aceleración (pendiente reciente − media) | LASSO no la elige: la progresión ya está en el modelo | No |
| **M32** | Manos: escritura (4) y cortar la comida (5a) | Cortar la comida protege de la sonda (HR 0,94) como se esperaba, pero no mejora | No |
| **M33** | Peso perdido en 3 meses | Sentido correcto (HR 1,02 por punto), sin ganancia | No |
| **M34** | El Escorial (solo lo registrado hasta la visita) | +0,0005 en sonda, −0,0004 en VNI | No |
| **M35** | Antecedente de aspiración o neumonía | HR 1,5 en sonda (esperado), pero es raro: sin ganancia | No |
| **M36** | **Umbrales «a tiempo»** por paciente (aviso ≥ 1 mes antes y con FVC ≥ 50 %) | Con los umbrales actuales, rojo + amarillo avisa **a tiempo al 78 %** de los que necesitarán sonda (techo posible: 84 %), con **6,3 meses** de antelación mediana; detecta al 94 %. El amarillo al 6 % ganaría 4,5 puntos a cambio de avisar a 5 de cada 100 pacientes más | **Se mantienen 20 % y 10 %**. El amarillo actual ya consigue el 93 % de lo que se puede conseguir. El «óptimo por paciente» del rojo (4-7 %) lo pondría casi a la altura del amarillo y pediría hablar de la gastrostomía al 64 % de los pacientes: el rojo debe seguir significando «ahora» |

Correcciones antes de ejecutar (revisión de Fabian):
- **Falsa alarma** = aviso a quien **no llega a necesitar** la sonda. Antes también contaba a quien la necesitaba más de 12 meses después: era a la vez acierto y fallo, y castigaba avisar pronto.
- Si la visita del aviso **no tiene FVC**, se usa la **siguiente** medida (la FVC en ELA no sube). Antes, avisar antes podía salir «peor» solo por no tener espirometría ese día: la curva no era monótona.
- **El Escorial** solo con lo registrado hasta la visita (antes, el máximo de todo el seguimiento).

**Hallazgo para contar:** en **inicio espinal** el rojo solo llega a tiempo al 40 % (en bulbar, al 71 %). La FVC cae por
debajo del 50 % antes de que suba el riesgo de sonda a 6 meses: en estos pacientes el aviso útil es el **amarillo y la
ventana segura** (que miran la respiración), no el rojo. Por eso el nivel de alerta tiene las dos piezas.

### 🥊 Retadores (M7): ¿gana la IA compleja?

Misma prueba, IC 95 % bootstrap por paciente de la diferencia con el Cox ([informe](../reports/retadores_proact.md)):

| Modelo | C-index sonda | C-index VNI | IPA sonda / VNI 6 m | ¿Explicable? |
|---|---|---|---|---|
| **Atempo (Cox + LASSO)** | **0,882** | **0,784** | 0,271 / 0,130 | **Sí** (HR por variable) |
| Gradient boosting (estilo XGBoost) | 0,884 (Δ +0,002, IC −0,005 a 0,009) | 0,767 (**Δ −0,017**, IC −0,032 a −0,003) | 0,285 / 0,110 | No |
| Bosque aleatorio de supervivencia | 0,889 (Δ +0,007, IC 0,001 a 0,013) | 0,786 (Δ +0,002, IC −0,008 a 0,014) | 0,284 / 0,141 | No |

**Conclusión:** la IA compleja gana como mucho **0,007 en sonda** (el bosque) y **nada en VNI** (el boosting incluso pierde). Lo que hay en los datos ya lo captura un modelo que el médico puede leer variable a variable. **Nos quedamos con el Cox.** La estabilidad de la selección (50 remuestreos) está en el mismo informe: deglución, bulbar, FVC, edad y peso entran siempre en el de sonda; disnea, ortopnea, FVC y su pendiente, siempre en el de VNI.

## Líneas futuras (se cuentan en Devpost, no se hacen ahora)

- **El Escorial** (certeza diagnóstica) como variable: falta en muchos pacientes de PRO-ACT y hay que unificar versiones de los criterios.
- **Seguimiento a 18 meses:** nos quedamos en 12 (M1) porque pasado un año quedan pocos pacientes en PRO-ACT y las cifras serían poco fiables.
- **Validación externa** con datos del IDIBELL (otra población, práctica clínica real en lugar de ensayos).
- **Recalibración local:** la app ya tiene el mecanismo (`retrain.recalibrate`) para ajustar el modelo con los pacientes del propio hospital.

## Lo que NO hacemos (y por qué)

- **Deep learning o modelos conjuntos complejos:** perderíamos la explicabilidad y el tiempo, sin ganancia demostrada con este tamaño de datos.
- **Ajustar el umbral del nivel de alerta mirando la prueba:** sale de la relación de daños (un supuesto clínico declarado antes de ver resultados), no de lo que mejor queda en prueba.
- **Entrenar castigando más los falsos negativos:** descalibra las probabilidades (ver M14).
- **Añadir variables sin medir si aportan:** cada cambio se compara contra el anterior.
- **Usar como variable los ítems que definen los eventos** (5 y 12): sería hacer trampa.
- **Usar las fechas reales de PEG como variable:** solo validan.

## Método: cómo decidimos si un cambio se queda

**Cambio respecto a la primera versión de este documento:** decidir mirando la prueba haría que la prueba dejara de ser una prueba (elegiríamos lo que mejor sale *en esos pacientes*). Ahora **todas las decisiones se toman con validación cruzada dentro del entrenamiento** y la prueba se usa **una sola vez**, al final.

1. **Partición fija** por paciente 80/20 (`features.patient_split`, semilla 42). Validación cruzada de **5 pliegues por paciente** dentro del 80 %, con la rejilla de penalización `0,002 · 0,005 · 0,01 · 0,02 · 0,05 · 0,1 · 0,2`.
2. **Fase 1 · cada cambio por separado** frente a E0: W (M2), B (M3), S (M4), D (M13), L (M10), I (M9). Cada variante con su mejor penalización.
3. **Criterio para quedarse** (en validación cruzada):
   - mejora el C-index medio (N y R) en ≥ 0,003 **o** el IPA medio a 6 meses en ≥ 0,005;
   - **y** no empeora el C-index de ningún evento en más de 0,005 ni su IPA en más de 0,01.
   Si empata, gana lo más sencillo.
4. **Fase 2 · combinación:** se juntan los cambios que se quedan y se prueba quitar cada uno. Si quitar una pieza no empeora, se quita (más sencillo).
5. **Final:** penalización con la **regla de 1 error estándar** (M5), ajuste con todo el entrenamiento, **una evaluación en prueba** con intervalos **bootstrap por paciente** (M6, 200 remuestreos), y **sensibilidades** con otra definición de R y sin regla de confirmación (mismos pacientes de prueba).
6. **Comprobación de signos clínicos** automática: p. ej. peor deglución → más riesgo de sonda; FVC más baja → más riesgo de VNI; bicarbonato alto → más riesgo de VNI. Un signo al revés se marca para revisarlo.
7. **Transparencia:** el informe incluye también el resultado en prueba de todas las variantes, marcado como "no se usó para decidir".

## Cómo se ejecuta

```bash
python tools/experiments.py --data raw --jobs 100      # MareNostrum: tools/mn5/modelo_definitivo.slurm
python tools/experiments.py --data synthetic --quick   # prueba rápida en el portátil (~1 min)
```

Unos 250 ajustes de Cox repartidos entre los núcleos de un nodo. Escribe `reports/experimentos_<datos>.md` y `.json` (solo cifras agregadas) y guarda el modelo final en `models/` (local, no se sube).

## Registro de experimentos

Resultados de PRO-ACT (validación cruzada de 5 pliegues por paciente dentro del entrenamiento; la fila final, en prueba con IC 95 % bootstrap). Informe completo: [reports/experimentos_proact.md](../reports/experimentos_proact.md) · análisis y figuras: [reports/modelo_final_proact.md](../reports/modelo_final_proact.md).

| Exp. | Cambio | C-index N | C-index R | IPA N / R 6 m | Nº variables | ¿Se queda? | Por qué |
|---|---|---|---|---|---|---|---|
| E0 | Punto de partida | 0.860 | 0.752 | 0.224 / 0.121 | 38 | — |  |
| +W | M2 pesos por paciente | 0.856 | 0.750 | 0.206 / 0.090 | 38 | ❌ | empeora ipa_N, ipa_R (ΔC N -0.004 · ΔC R -0.002 · ΔIPA N -0.018 · ΔIPA R -0.031) |
| +B | M3 ítems bulbares | 0.861 | 0.752 | 0.223 / 0.121 | 39 | ❌ | no mejora lo suficiente (ΔC N +0.001 · ΔC R -0.000 · ΔIPA N -0.001 · ΔIPA R -0.000) |
| +S | M4 efectos curvos | 0.861 | 0.753 | 0.225 / 0.125 | 42 | ❌ | no mejora lo suficiente (ΔC N +0.000 · ΔC R +0.001 · ΔIPA N +0.001 · ΔIPA R +0.004) |
| +D | M13 duración | 0.860 | 0.752 | 0.224 / 0.121 | 39 | ❌ | no mejora lo suficiente (ΔC N +0.000 · ΔC R +0.000 · ΔIPA N -0.000 · ΔIPA R +0.000) |
| +L | M10 analíticas | 0.861 | 0.762 | 0.224 / 0.139 | 47 | ✅ | mejora (ΔC N +0.000 · ΔC R +0.010 · ΔIPA N +0.000 · ΔIPA R +0.018) |
| +I | M9 interacciones | 0.860 | 0.752 | 0.224 / 0.122 | 41 | ❌ | no mejora lo suficiente (ΔC N -0.000 · ΔC R -0.000 · ΔIPA N +0.001 · ΔIPA R +0.001) |
| **Final** | **E0+L**, penalización 1 EE (0,005), prueba una vez | **0.882 [0.868-0.894]** | **0.784 [0.763-0.805]** | 0.271 [0.233-0.306] / 0.130 [0.084-0.171] | 38 (17 sonda + 21 VNI) | ✅ | En prueba: frente a Lizio 2026 (mismas visitas) +0.023 [0.014-0.032]; frente a la línea base +0.110 (N) y +0.088 (R). Todos los signos clínicos ✅ |

**Lectura:** solo las analíticas suman (sobre todo en VNI: el bicarbonato y el cloro reflejan la retención de CO₂). El resto no mejora y se descarta: el modelo final es sencillo y cada pieza está justificada. Los pesos por paciente empeoran la calibración. **Calibración:** buena en la media (sonda: 10,2 % predicho frente a 10,2 % observado), pero la pendiente es > 1 (1,29 sonda; 1,14 VNI): el modelo es algo prudente en los extremos (la penalización 1 EE encoge los efectos). El subgrupo de inicio bulbar ordena peor (C 0,78) porque casi todos tienen ya disfagia; la ficha baja el nivel de confianza en ese caso.

## Fuentes que justifican las decisiones

| Decisión | Fuente |
|---|---|
| M1 · censura en el horizonte desde cada visita | van Houwelingen 2007 (*landmarking*), descrito en [Nicolaie et al. 2019, arXiv:1904.09002](https://arxiv.org/pdf/1904.09002) y [Putter y van Houwelingen, *Landmarking 2.0*](https://arxiv.org/pdf/2103.16252) |
| M2 · peso 1 / nº de visitas | Williamson, Datta y Satten 2003, *Biometrics* 59:36-42 (*informative cluster size*): con muchas visitas por paciente, y más visitas en quien progresa despacio, el número de visitas es informativo. Resumen en [R Journal 2022 (htestClust)](https://journal.r-project.org/articles/RJ-2022-024/RJ-2022-024.pdf) |
| M3 · ítems bulbares por separado | El habla suele ser el primer síntoma bulbar en empeorar ([Sci Rep 2022](https://link.springer.com/10.1038/s41598-022-19651-1)); el ítem 3 ≤ 3 tiene sensibilidad 79 % frente a videofluoroscopia ([PMC10965990](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10965990/)) |
| M4 · efectos curvos | Las guías usan umbrales de FVC (PEG con FVC > 50 %, AAN/EFNS): el riesgo no es lineal cerca del umbral |
| M5 · regla de 1 EE | Breiman et al. 1984; Hastie, Tibshirani y Friedman, *ESL* §7.10 |
| M14 · umbral por relación de daños | Pauker y Kassirer 1980, *NEJM* (umbral de tratamiento); Vickers y Elkin 2006, *Med Decis Making* (curva de decisión y beneficio neto) |
| M6 · bootstrap por paciente | Las visitas de un paciente no son independientes: se remuestrea al paciente entero |
| M10 · bicarbonato y cloro | Manera et al. 2021 (bicarbonato y exceso de base en ELA) y [Manera et al. 2023, cloro como marcador de fallo respiratorio](https://pubmed.ncbi.nlm.nih.gov/37293667/); criterio polaco de VNI con bicarbonato > 27-28 mmol/L |
| M10 · creatinina y albúmina | [Chiò et al. 2014, *JAMA Neurology*](https://iris.unito.it/bitstream/2318/153857/2/Chio%202014%20JAMA%20N%20-%20Amyotrophic.pdf): creatinina refleja masa magra y predice supervivencia; la albúmina es menos consistente |
| Comparación externa | [Westeneng et al. 2018 (ENCALS), *Lancet Neurol*](https://eprints.whiterose.ac.uk/131617): C = 0,78 para el compuesto VNI/traqueostomía/muerte; sirve de referencia del orden de magnitud |

## Coste estimado

- M1-M6, M9, M10 y M13: implementados (`features.py`, `load.py`, `models.py`, `experiments.py`).
- M7-M8: **~1 h** (Pau).
- M10: **~2 h** (Pau, ya en #33).
