# 18 · El modelo de Atempo, explicado

Ficha del modelo en lenguaje claro, para el equipo y para el jurado. Los detalles técnicos y el
registro completo de decisiones están en [15_decisiones_modelo.md](15_decisiones_modelo.md); las
cifras, en los informes de `reports/` (todos con datos agregados, nunca de pacientes).

## 1 · Qué hace

En **cada visita** de un paciente con ELA, Atempo responde a tres preguntas:

1. ¿Qué probabilidad tiene de **necesitar sonda** (gastrostomía) en 3, 6 y 12 meses?
2. ¿Y de **cumplir criterios de VNI** (ventilación no invasiva)?
3. Si aparece una de las dos, **¿cuál llegará antes?**

Con eso da un **nivel de alerta**, explica **por qué** (los 3 factores que más pesan en ESE paciente),
dice **qué ha cambiado** desde la visita anterior, proyecta **la FVC** con su margen de error y
enseña **cuánto se fía** de sí mismo.

## 2 · Con qué datos

- **PRO-ACT**: 9.421 pacientes de ensayos clínicos de ELA con visitas repetidas.
- **Sonda** = la deglución llega a «necesita sonda» (ítem 3 ≤ 1) o hay fecha de gastrostomía.
  Validado con 278 gastrostomías reales: el 84 % se detecta, el 70 % en la misma visita
  ([informe](../reports/validacion_eventos.md)).
- **VNI** = ítem 12 de la ALSFRS-R ≤ 3 (insuficiencia respiratoria: ya usa ventilación). Solo existe en la
  escala revisada; como análisis de sensibilidad, también FVC < 50 %.
- **Muerte** = riesgo competitivo: quien fallece antes ya no puede necesitar sonda (si no se tiene
  en cuenta, el riesgo se exagera en los más graves).
- **Reparto**: 7.536 pacientes para aprender y **1.885 apartados como examen**. Ninguna decisión se tomó
  mirando el examen: todas se tomaron con validación cruzada en el entrenamiento (en el MareNostrum 5).
  Para ser honestos: durante el desarrollo se puntuaron en el examen tres versiones del modelo (v6, v7 y
  v8); las cifras son las de la última.

## 3 · Cómo está hecho (y por qué)

| Pieza | Qué es | Por qué |
|---|---|---|
| **Una predicción por visita** («landmarking») | En cada visita, el modelo solo mira lo que se sabía hasta ese día | Es como se usará en la consulta. Nunca mira el futuro |
| **Modelo de Cox por causa** | Para cada factor aprende «esto multiplica el riesgo por tanto» | El médico puede leerlo variable a variable |
| **LASSO** | Quita solo las variables que no aportan | Menos variables, menos ruido, más fácil de explicar |
| **Tres submodelos** | Sonda (frente a muerte), VNI (frente a muerte) y «¿cuál antes?» | Cada pregunta tiene su respuesta |
| **Recalibración** | Ajuste final de los números para que «20 %» signifique de verdad 20 de cada 100 | Se calcula solo con el entrenamiento (validación cruzada), nunca con el examen |

**Variables que puede usar**: edad, sexo, tipo de inicio, riluzol, tiempo de evolución, velocidad de
progresión (ΔFS), la escala ALSFRS-R (deglución, subescalas, disnea, ortopnea y sus pendientes),
FVC (última, mínima y pendiente), peso (perdido, pendiente e IMC), estadio de King's y analíticas
(creatinina, cloro, bicarbonato, albúmina).

## 4 · Las decisiones, una a una

| # | Decisión | En fácil |
|---|---|---|
| 1 | Probamos **7 ideas** para mejorar el modelo base y **solo nos quedamos con las analíticas** | Las otras 6 (pesos por ensayo, ítems bulbares por separado, curvas, variables dinámicas, interacciones y elastic net) no mejoraban lo suficiente fuera de la muestra. Ver M1-M6 y M24 en docs/15 |
| 2 | **Que falte un dato nunca baja el riesgo** | El modelo había aprendido que «no tener analítica» o «no tener peso reciente» bajaba el riesgo de VNI: era una casualidad de cómo recogía datos cada ensayo. En la consulta faltarán a menudo, así que se quitaron. Si falta, se usa el valor típico. Que falte la FVC sí sube el riesgo (suele faltar en quien ya no puede soplar) y se mantiene |
| 3 | **Recalibrar los tres submodelos** con validación cruzada dentro del entrenamiento | Eran algo tímidos: decían 79 y pasaba 86. La corrección tiene en cuenta a los pacientes que dejan de venir antes de 6 meses (pesos IPCW); sin eso, la primera versión subía de más el riesgo medio. Regla fijada antes del examen: solo se corrige si se aleja más de un 10 % |
| 4 | **Probar IA más compleja** (boosting tipo XGBoost y bosque aleatorio) | Ganan como mucho 0,007 en sonda y nada en VNI. **Nos quedamos con el modelo que se puede explicar** |
| 5 | **«Escala antigua» no se enseña como motivo** | Es un ajuste por el tipo de ensayo, no algo del paciente. En la consulta siempre vale 0 |
| 6 | **Umbrales con fórmula** (sección 6 bis) | Rojo de sonda 20 %, amarillo 10 %, aviso respiratorio 14 %. Salen de la teoría de la decisión y coinciden con lo que dicen los datos |

## 5 · Qué ha aprendido

Tabla completa, en unidades clínicas: [efectos_clinicos_proact.md](../reports/efectos_clinicos_proact.md).

**Sonda** — lo que más pesa:
- **Deglución** (ítem 3): cada punto menos multiplica el riesgo por ~1,7.
- **Subescala bulbar**: 3 puntos menos, ×1,7.
- **Inicio bulbar** ×1,5; **peso perdido** (5 % más, ×1,16); **FVC**, **edad** y **velocidad de progresión**.

**VNI** — lo que más pesa:
- **FVC**: 10 puntos menos, ×1,2.
- **Disnea** y **ortopnea**: cada punto menos, ×1,25.
- **Creatinina baja** (menos masa muscular) ×1,3 por 20 µmol/L; **hombre** ×1,5; **edad**, **estadio de King's**, **cloro bajo** y **bicarbonato alto** (retención de CO₂).

**Todos los efectos con una expectativa clínica clara van en el sentido esperado.** Los que no
tienen una expectativa clara están explicados en la tabla (p. ej. «a igual estado, quien lleva más
tiempo enfermo progresa más despacio»).

**Estabilidad**: reentrenando el modelo 50 veces con otros pacientes, deglución, subescala bulbar,
FVC, edad y peso entran **siempre** en el de sonda; FVC, disnea, ortopnea, creatinina y edad,
siempre en el de VNI.

## 6 · Cómo de bien funciona (examen: 1.885 pacientes que no había visto)

| | **Sonda** | **VNI** |
|---|---|---|
| **¿Sabe quién va antes?** (C-index, IC 95 %) | **0,882** (0,868-0,894) | **0,787** (0,769-0,808) |
| … el modelo publicado (Lizio 2026) | 0,859 → **ganamos por +0,023** (0,014-0,032), mismas visitas | — |
| … un modelo sencillo (ΔFS + inicio bulbar) | 0,773 → ganamos por +0,110 | 0,695 → +0,092 |
| … boosting tipo XGBoost / bosque aleatorio | 0,884 / 0,889: el bosque gana por +0,007 (IC 0,001-0,013), menos de una centésima | 0,767 / 0,786: el boosting pierde (−0,017) |
| **¿Mejor que decir la media a todos?** (IPA a 6 meses) | **+0,28** (Lizio: −0,15, peor que la media) | **+0,14** |
| **¿Sus números son verdad?** Riesgo medio a 6 meses | Predice **10,3 %**, pasan **10,2 %** | Predice 18,3 %, pasan 15,1 %: **sobrestima** la VNI |
| **Nivel de alerta** (umbrales de la sección 6 bis) | Por visitas: el rojo está encendido en **67** de cada 100 visitas a las que sigue una sonda en 6 meses; rojo + amarillo, en **91**. De las visitas en verde, 98 de cada 100 no la necesitan en 6 meses | Aviso respiratorio: en **86** de cada 100 visitas previas a la VNI; salta en el 47 % de las visitas |

**Aviso temprano** (simulación con los pacientes del examen que llegaron a la sonda): el rojo se
habría encendido al menos un mes antes en el **76 %**, con una mediana de **4,4 meses**, con la FVC al **68 %**; en la realidad la sonda llegó
con la FVC al **47 %**. De los que llegaron tarde (FVC < 50 %), a casi la **mitad (49 %)** se le habría
avisado a tiempo. El precio: de cada 100 avisos, 64 acaban en sonda en 12 meses y 27 son de pacientes
que fallecen antes ([informe](../reports/aviso_temprano_proact.md)).

**¿Funciona igual en todos?** Mujeres y hombres, menores y mayores de 65: C-index de sonda entre
0,87 y 0,90. El grupo más difícil es el **inicio bulbar** (0,78), y la ficha lo avisa bajando la
confianza.

Informe completo: [modelo_final_proact.md](../reports/modelo_final_proact.md).

**Cómo leer cada número:**
- **C-index** («¿sabe quién va antes?»): de cada 100 parejas de pacientes, en cuántas le da más riesgo
  al que necesitará antes la sonda. 0,5 = tirar una moneda; 1 = perfecto.
- **Calibración** («¿sus números son verdad?»): como el hombre del tiempo. Si dice «20 %», de los
  pacientes a los que se lo dice deberían necesitarla unos 20 de cada 100.
- **IPA**: cuánto mejor es que decir a todos la media (0 = igual que la media; negativo = peor).
- **Sensibilidad**: de 100 que necesitarán sonda en 6 meses, a cuántos avisa.
  **Especificidad**: de 100 que no, a cuántos deja tranquilos.

## 6 bis · Los umbrales: de dónde sale cada número

**La fórmula** (teoría de la decisión; Pauker y Kassirer 1980, Vickers y Elkin 2006). Avisar compensa
cuando lo que se gana con los que sí lo necesitan supera lo que se pierde con las falsas alarmas:

> `p × beneficio ≥ (1 − p) × daño`  →  **umbral = 1 / (1 + beneficio/daño)**

Si llegar tarde es **N veces peor** que actuar antes de tiempo, el umbral es **1 / (1 + N)**.

| Umbral | Relación de daños | Por qué esa relación | ¿Qué dicen los datos? |
|---|---|---|---|
| 🔴 **Sonda: 20 %** | 4:1 | La gastrostomía es un procedimiento invasivo: una falsa alarma pesa. Pero hacerla tarde (FVC < 50 %, mucho peso perdido) es más arriesgado y peor tolerada (guías EFNS/EAN, ProGas 2015) | Detecta 67 de cada 100; 2,3 avisos por cada caso real |
| 🟡 **Sonda: 10 %** | 9:1 | «Vigilar de cerca»: la acción (más controles, hablarlo con el paciente) apenas tiene coste | **Coincide con el equilibrio estadístico (Youden, 9,5 %)**. Rojo + amarillo detecta a 91 de cada 100 |
| 🫁 **VNI: 14 %** | 6:1 | La acción es **adelantar la evaluación respiratoria** (espirometría, gasometría, neumología): poco invasiva. Llegar tarde a la VNI resta supervivencia y calidad de vida (Bourke 2006) | **Coincide con Youden (15,5 %)**. Detecta 86 de cada 100 |

Los tres están dentro del **rango útil** de la curva de decisión (el modelo da más beneficio que
avisar a todos o a nadie entre el 2 % y el 56 % en sonda, y el 48 % en VNI). Todo se eligió con
validación cruzada en el entrenamiento; el examen solo mide. Las alternativas (2:1, 3:1, sensibilidad
≥ 90 %…) y lo que daría cada una están en [umbrales_proact.md](../reports/umbrales_proact.md), y en
la app se puede cambiar la relación de daños con un número.

**¿Llega el aviso a tiempo?** La pregunta que de verdad importa no es «¿acierta en esta visita?», sino «¿avisa a
cada paciente **mientras la gastrostomía aún es segura** (FVC ≥ 50 %)?». Paciente a paciente, en el examen:

| | Rojo solo (20 %) | **Rojo + amarillo (20 % y 10 %)** |
|---|---|---|
| Avisados **a tiempo** (≥ 1 mes antes y con FVC ≥ 50 %) | 57 de cada 100 | **78 de cada 100** (el máximo posible es 84) |
| Detectados con ≥ 1 mes de margen | 79 | **94** |
| Antelación mediana | 4,7 meses | **6,3 meses** |

Los 16 que nunca se pueden avisar a tiempo ya llegan a la primera visita con la FVC < 50 % o sin margen. En **inicio
espinal** el rojo solo llega a tiempo a 40 de cada 100: la respiración cae antes de que suba el riesgo de sonda, y
quien los avisa es el amarillo con la ventana segura. Detalle en [umbrales_a_tiempo_proact.md](../reports/umbrales_a_tiempo_proact.md).

## 7 · Comprobaciones de que lo que enseña es verdad

| Qué enseña la ficha | Comprobación | Resultado |
|---|---|---|
| «Probablemente la respiración (83 de cada 100)» | De los pacientes a los que dice eso, ¿a cuántos les llegó antes la VNI? | Dice 83 y pasa en **84**; «deglución»: dice 78 y pasa en 81. AUC 0,87 |
| Los 3 factores del «¿por qué?» | ¿Explican el riesgo del paciente? ¿Salen igual si se reentrena el modelo? | Explican el **89 %** del riesgo (sonda) y el 79 % (VNI). El factor principal sale igual en el **94 %** / 84 % de 50 modelos reentrenados |
| La banda de incertidumbre | 50 modelos reentrenados con otros pacientes | Anchura media a 6 meses: 4 puntos (sonda) y 8 (VNI); el riesgo de la ficha cae dentro de la banda en el 98-100 % de los pacientes |
| El cono de la FVC | Error a 6 meses frente a «la FVC seguirá igual» | 8,1 frente a 10,6 puntos; el margen del 80 % acierta en el 84 % ([informe](../reports/cono_fvc_proact.md)) |
| Aviso temprano | Simulación: ¿cuándo se habría encendido el rojo? | 4,4 meses antes (en el 76 %), FVC 68 % frente a 47 % |

Informe completo: [validacion_modelo_proact.md](../reports/validacion_modelo_proact.md).

## 7 bis · Cómo aprende con los pacientes del hospital (sin engañarse a sí mismo)

En la página **Modelo** de la app:

1. **En cada visita** el pronóstico se recalcula con toda la historia. Automático.
2. **Recalibrar** con los resultados del hospital: ajusta los números para que «20 %» sea 20 de cada
   100 *en ese hospital*. No cambia el orden de los pacientes ni las explicaciones y **no necesita
   PRO-ACT**. Se activa con al menos 30 pacientes seguidos y 10 con el evento; enseña el antes y el
   después (medido con validación cruzada) antes de aplicarlo.
3. **Reentrenar** un candidato con **la misma receta** que el modelo vigente, con PRO-ACT + los
   pacientes del hospital. Solo se activa si pasa una **puerta de calidad doble**: no empeora en los
   pacientes de prueba de PRO-ACT **ni** en pacientes del hospital apartados.

**Nada cambia solo**: cada cambio necesita aprobación humana y siempre se puede volver atrás (es lo
que piden el Reglamento europeo de IA y el de productos sanitarios para los modelos que aprenden).

**La trampa que evitamos: la profecía autocumplida.** Si Atempo avisa y por eso se adelanta la
gastrostomía, esa fecha refleja nuestra decisión, no cuándo la necesitaba el paciente. Si el modelo
aprendiera de ella, se daría la razón a sí mismo y avisaría cada vez antes. Por eso, para aprender,
la sonda y la VNI se definen **solo por criterios clínicos** (deglución, FVC, disnea), y si la
intervención llegó antes, el paciente cuenta como «seguido hasta ese día», no como evento.

## 8 · Límites (lo decimos nosotros antes de que nos lo pregunten)

- **Datos de ensayos clínicos**: pacientes algo más sanos y mejor seguidos que en la consulta.
  Probado entrenando con unos ensayos y examinando en otros (dentro de PRO-ACT, así que no es una validación
  externa): **ordena casi igual de bien** (C-index 0,886 y 0,860, frente a 0,891 y 0,878), **pero los números se
  desplazan** en los dos sentidos. En el IDIBELL habría que **recalibrar con sus datos** (la app ya lo hace).
- **Inicio bulbar**: casi todos tienen ya disfagia y cuesta más distinguirlos (C-index 0,78).
- **VNI en fases avanzadas** (FVC < 50 %): casi todos están ya en riesgo y ordena peor. Su valor está
  en las visitas tempranas e intermedias, que es cuando se puede adelantar la decisión.
- **Explicaciones**: en 1 de cada 3 pacientes dos factores están casi empatados y el principal puede
  cambiar de un modelo a otro. Por eso la ficha enseña 3 factores, no 1.
- **No es un estudio de impacto**: la simulación de aviso temprano dice que la información estaba en
  los datos, no que el equipo hubiera actuado antes.
- **Apoya, no decide**: la decisión es del paciente y del equipo.

## 9 · Lo que haríamos después

Validación externa con los datos del IDIBELL; horizontes más largos (18 meses); añadir la frecuencia
respiratoria y el pulso (mejoran algo la VNI en validación cruzada, M29); recalibración local automática con los primeros 50-100 pacientes del hospital.
