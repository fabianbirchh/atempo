# 15 · Decisiones del modelo antes de entrenar con datos reales

> "Más inteligente" no es más complejo: es que el modelo aprenda **lo que importa clínicamente**, **sin hacer trampas** y **sin dejar de ser explicable**. Este documento fija qué cambiamos antes del primer entrenamiento con PRO-ACT, por qué, y cómo medimos si cada cambio ayuda.
>
> Estado: **decidido, sin implementar** (12/12). Responsables: Fabian + Pau ([docs/14](14_plan_sabado.md)).
> Tareas: M1-M5 [#35](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/35) · M6 [#36](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/36) · M7-M8 [#37](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/37) · M9 [#38](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/38) · M10 [#33](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/33) · M11 [#32](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/32) · M12 [#30](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/30)

## Punto de partida (lo que hay ahora)

| Pieza | Ahora | Código |
|---|---|---|
| Unidad de predicción | Cada visita (*landmarking*), solo con datos del pasado | `features.py` |
| Eventos | N, R y fallecimiento como riesgos que compiten, con la regla de confirmación | `events.py` |
| Modelo | Cox por causa con LASSO (`l1_ratio = 0,9`), reajuste con errores robustos agrupados por paciente | `models.py` |
| Fuerza del LASSO | La que da el C-index máximo en validación cruzada por pacientes | `models.choose_penalizer` |
| Seguimiento | Todo lo que queda desde la visita (a veces > 3 años) | `features.py` |
| Peso de cada paciente | Proporcional a su número de visitas | — |
| Variables bulbares | Subescala bulbar (se quitaron los ítems 1 y 2 por colinealidad exacta) | `features.FEATURES` |
| Efectos | Lineales | — |
| Métricas | Sin intervalo de confianza | `evaluate.py` |

## Decisiones

### 🥇 Imprescindibles (antes del primer entrenamiento)

| # | Decisión | Por qué | Cómo |
|---|---|---|---|
| **M1** | **Cortar el seguimiento a 18 meses desde cada visita** (censura administrativa) | Predecimos a 3, 6 y 12 meses. Lo que pasa a los 3 años añade ruido, y el supuesto de riesgos proporcionales se cumple mucho peor en periodos largos | En `features.py`, si el tiempo al evento es > 18 meses → censurado a los 18. Parámetro `config.MAX_FOLLOWUP_MONTHS = 18` |
| **M2** | **Cada paciente pesa lo mismo** | Con una fila por visita, los pacientes de ensayos largos (20 visitas) dominan sobre los cortos (3). El modelo debe aprender de pacientes, no de visitas | Peso de cada fila = 1 / nº de visitas del paciente (`weights_col` en lifelines). Se mantienen los errores robustos por paciente |
| **M3** | **Ítems bulbares por separado: habla (1), salivación (2), deglución (3)** en lugar de la subescala | Clínicamente, **el habla y la saliva empeoran antes que la deglución**: son la señal temprana que buscamos. La suma esconde qué ítem cae | Quitar `bulbar` de `FEATURES` y añadir `q1`, `q2` (`q3` ya está). Así desaparece la colinealidad exacta (suma = partes). Igual para las pendientes |
| **M4** | **Efectos curvos en FVC, ΔFS, edad y meses de evolución** | Bajar la FVC de 90 a 80 no es lo mismo que de 60 a 50: cerca del 50 % cada punto pesa mucho más. Un efecto lineal no lo capta | *Splines* cúbicos restringidos con 3 nodos (percentiles 10, 50 y 90) en esas 4 variables. Se explica con la **curva del efecto** ("riesgo según la FVC"), no con un coeficiente |
| **M5** | **Elegir el modelo más sencillo que rinde igual** (regla de 1 error estándar) | Con el mismo rendimiento, menos variables = más estable, menos sobreajuste y más fácil de explicar | En `choose_penalizer`: entre las penalizaciones cuyo C-index medio está a ≤ 1 error estándar del mejor, la más fuerte. Rejilla más fina (`0,005-0,2`) y 5 pliegues |
| **M6** | **Métricas con intervalo de confianza** | Sin margen no podemos afirmar "PEGasus supera a Lizio". Con un intervalo, sí (o no) | *Bootstrap* por pacientes (200 remuestreos) en el conjunto de prueba: C-index, AUC a 6 meses, Brier/IPA y pendiente de calibración, con IC 95 %. También la **diferencia** PEGasus − Lizio con su IC |

### 🥈 Para saber si dejamos rendimiento sobre la mesa

| # | Decisión | Por qué | Cómo |
|---|---|---|---|
| **M7** | **Modelo retador** (solo para comparar) | Si un modelo opaco y potente gana por poco, el nuestro está bien; si gana por mucho, nos falta algo (no linealidad, interacciones) | `GradientBoostingSurvivalAnalysis` de scikit-survival, por causa, con las mismas variables y la misma partición. **No entra en la app** |
| **M8** | **Prueba de robustez «entre épocas»** | PRO-ACT no trae el ensayo de cada paciente, pero la escala antigua y la revisada separan ensayos de épocas distintas. Es lo más parecido a validar en otro hospital | Entrenar con pacientes de escala revisada → probar en los de escala antigua (solo N, porque R no es definible en la antigua), y al revés |
| **M9** | **Dos interacciones con sentido clínico** (solo si M1-M5 van bien) | La FVC al 70 % cayendo rápido es peor que al 70 % estable; la deglución pesa distinto si el inicio fue bulbar | `fvc_last × fvc_slope` y `bulbar_onset × q3`. Entran solo si mejoran en prueba |

### 🥉 Ampliaciones de Pau (mismo método)

| # | Decisión | Tarea |
|---|---|---|
| **M10** | Analíticas: **bicarbonato** (retención de CO₂ → respiración), **albúmina** (nutrición), **creatinina** (masa muscular), cloruro, y El Escorial. Último valor ≤ visita + pendiente, más un indicador de dato que falta | [#33](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/33) |
| **M11** | Fechas reales de gastrostomía y de fallo respiratorio para **validar** los eventos (no para entrenar) | [#32](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/32) |
| **M12** | Rendimiento por subgrupos (sexo, edad, inicio) | [#30](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/30) |

## Lo que NO hacemos (y por qué)

- **Deep learning o modelos conjuntos complejos:** perderíamos la explicabilidad y el tiempo, sin ganancia demostrada con este tamaño de datos.
- **Ajustar el umbral del semáforo mirando la prueba:** se fija en entrenamiento (sensibilidad ≥ 85 %) y punto.
- **Añadir variables sin medir si aportan:** cada cambio se compara contra el anterior.
- **Usar como variable los ítems que definen los eventos** (5 y 12): sería hacer trampa.
- **Usar las fechas reales de PEG como variable:** solo validan.

## Método: cómo decidimos si un cambio se queda

1. **Siempre la misma partición** de pacientes (`features.patient_split`, misma semilla) y la misma rejilla.
2. **Criterio para quedarse:**
   - mejora el C-index de N o de R en ≥ 0,005 sin empeorar el otro;
   - o mejora la calibración sin empeorar la discriminación;
   - y tiene sentido clínico (signo y forma del efecto).
   Si empata, gana lo más sencillo.
3. **Orden de los experimentos** (cada uno parte del anterior que se haya quedado):

| Exp. | Cambio | Quién |
|---|---|---|
| E0 | Modelo actual tal cual (**punto de partida**) | Fabian |
| E1 | + M1 (seguimiento a 18 meses) + M2 (pesos por paciente) | Fabian |
| E2 | + M3 (ítems bulbares por separado) | Fabian |
| E3 | + M4 (efectos curvos) | Fabian |
| E4 | + M5 (regla de 1 error estándar) | Fabian |
| E5 | + M10 (analíticas), una familia cada vez | Pau |
| E6 | M7 retador y M8 robustez (comparación, no cambian el modelo) | Pau |
| E7 | + M9 (interacciones), si hay tiempo | Fabian |
| **Final** | Reentrenar con lo que se haya quedado + **M6** (intervalos) → promover | Fabian |

4. **Sensibilidad del modelo final** (ya preparado): `--r-def item12_or_fvc` y `PEGASUS_EVENT_CONFIRM=0`.

## Registro de experimentos

Rellenad una fila por experimento (cifras en **prueba**). Es lo que contaremos como "aprendizaje".

| Exp. | Cambio | C-index N | C-index R | Pendiente de calibración N / R (6 m) | Nº variables | ¿Se queda? | Por qué |
|---|---|---|---|---|---|---|---|
| E0 | Punto de partida | | | | | — | |
| E1 | M1 + M2 | | | | | | |
| E2 | M3 | | | | | | |
| E3 | M4 | | | | | | |
| E4 | M5 | | | | | | |
| E5 | M10 | | | | | | |
| E6 | M7 / M8 | | | | | — | Comparación |
| E7 | M9 | | | | | | |
| Final | + M6 | | | | | ✅ | |

## Coste estimado

- M1-M6: cambios pequeños en `features.py`, `models.py`, `retrain.py` y `evaluate.py`. **1,5-2 h** contando los entrenamientos.
- M7-M8: **~1 h** (Pau).
- M10: **~2 h** (Pau, ya en #33).
