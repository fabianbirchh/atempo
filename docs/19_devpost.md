# 19 · Texto para Devpost

Listo para copiar en el formulario de Devpost (entrega: domingo 13/12 a las 12:00). Cada sección
corresponde a un campo. Las cifras salen de `reports/` y del paper (`paper/atempo_paper.pdf`); todas
son agregadas.

---

**Nombre:** Atempo

**Lema:** Comer y respirar, a tiempo. El momento justo para la gastrostomía en la ELA.

**Reto:** *Menjar i respirar amb seguretat: quan és el moment de la gastrostomia en l'ELA?* (IDIBELL)

## Inspiración

En la ELA empeoran a la vez la capacidad de tragar y la de respirar. La gastrostomía (una sonda al
estómago) es más segura **antes** de que la capacidad vital forzada (FVC) baje del 50 %, pero en
PRO-ACT el **51 %** de las 263 gastrostomías registradas con FVC se hicieron por debajo de ese límite.
El equipo médico tiene que adivinar qué llegará antes, la sonda o la respiración, y cuánto margen
queda. Los modelos publicados predicen una sola vez y solo la nutrición.

## Qué hace

Atempo es la herramienta que la unidad de ELA tendría en la consulta, con dos interfaces:

**Equipo clínico.** Agenda del día ordenada por urgencia, lista de pacientes agrupada por lo que toca
hacer, nueva visita (ALSFRS-R, FVC y peso) y la ficha de cada paciente. En cada visita, el modelo:

1. Estima la probabilidad de **necesitar sonda** y de **cumplir criterios de VNI** a 3, 6 y 12 meses,
   con la muerte como riesgo competitivo, y **cuál llegará antes**.
2. Da un **nivel de alerta** (plantear la gastrostomía · vigilar de cerca · estable) con umbrales que
   salen de una fórmula de teoría de la decisión, y la **ventana segura** (meses hasta que el riesgo
   de VNI llega al 25 %).
3. **Explica por qué**: los 3 factores que más pesan en ese paciente, qué ha cambiado desde la visita
   anterior, cuánto fiarse del pronóstico, «pacientes como este», el cono de la FVC y un simulador
   «¿y si…?».
4. Enseña al lado los **criterios de las guías** (disfagia, pérdida de peso, IMC, FVC > 50 %),
   calculados sin el modelo: una **doble llave** auditable.
5. Registra **lo que se decide con la persona** (acepta, prefiere esperar, no la quiere…) y lo
   respeta: no insiste salvo que la situación empeore.
6. **Aprende de cada hospital**: se recalibra con sus pacientes y se reentrena con versiones; una
   versión nueva solo se activa si pasa una puerta de calidad doble y la aprueba una persona.

**Paciente y familia.** Su situación en lenguaje claro, sin cifras salvo que las pidan, en castellano
o catalán; qué es la gastrostomía, preguntas para la próxima visita, su calendario y una hoja para
casa.

## Cómo lo hemos hecho

- **Datos:** PRO-ACT, 9.421 pacientes y 83.614 visitas de ensayos clínicos de ELA, procesados solo
  en local (nunca en GitHub ni enviados a un LLM). Eventos definidos con la escala que el neurólogo ya
  pasa en cada visita (sonda: ítem 3 ≤ 1 o 5b; VNI: ítem 12 ≤ 3) y validados con 278 gastrostomías
  reales: detectamos el 84 %, el 70 % en la misma visita.
- **Modelo:** predicción dinámica (*landmarking*: cada visita es un punto de predicción y solo usa el
  pasado) con **Cox por causa y LASSO** para riesgos competitivos y recalibración fuera de pliegue.
  Partición por paciente: 7.536 para entrenar y **1.885 para la prueba**. Todas las decisiones, con
  validación cruzada en el entrenamiento; los experimentos, en el **MareNostrum 5**. 37 decisiones (M1-M37)
  documentadas una a una (docs/15).
- **Comparaciones en los mismos pacientes de prueba:** modelo publicado de Lizio et al. (2026), una
  regla sencilla (ΔFS + inicio bulbar), gradient boosting y bosque aleatorio de supervivencia.
- **Explicabilidad:** hazard ratios por variable, contribución de cada factor en cada paciente, 50
  modelos bootstrap para la banda de incertidumbre, casos parecidos con incidencias agregadas.
- **IA generativa, solo para redactar:** un narrador (Gemini, Ollama en local o plantillas) recibe la
  salida del modelo sin datos identificativos y la redacta para el médico, el paciente o la familia.
  No calcula ni decide: si el texto trae una cifra que no está en la salida del modelo, se descarta y
  se usan plantillas. Los pacientes de PRO-ACT nunca se envían a un LLM externo.
- **App:** Streamlit, SQLite local y Plotly; 58 tests automáticos.

## Resultados (1.885 pacientes de prueba)

| | Sonda | VNI |
|---|---|---|
| C-index (IC 95 %) | **0,882** (0,868-0,894) | **0,787** (0,769-0,808) |
| Modelo publicado (Lizio 2026), mismas visitas | 0,859 → **+0,023** (0,014-0,032) | — |
| Riesgo medio a 6 meses: predicho / observado | 10,3 % / 10,2 % | 18,3 % / 15,1 % (sobrestima) |

- **Aviso a tiempo, paciente a paciente:** rojo + amarillo avisa al **78 %** de quienes necesitarán
  sonda al menos un mes antes y con la FVC ≥ 50 %, con una mediana de **6,3 meses** de antelación
  (el máximo alcanzable es el 84 %).
- **Cajas negras:** el bosque aleatorio gana por +0,007 en sonda (menos de una centésima) y el
  boosting pierde en VNI; nos quedamos con el modelo que explica cada pronóstico.
- **Subgrupos:** C-index de 0,86 a 0,90 por sexo y edad; el inicio bulbar es el más difícil (0,78).

## Retos

- Pasar de «predecir un evento» a «avisar **a tiempo**»: evaluar por paciente, no por visita, y
  elegir los umbrales con una fórmula explícita en lugar de a ojo.
- Que la falta de un dato no bajara el riesgo (un artefacto de cómo cada ensayo recogía los datos).
- Evitar la **profecía autocumplida**: si una alerta adelanta la gastrostomía, esa fecha no puede
  enseñar al modelo; para aprender, los eventos se definen solo por criterios clínicos.
- Explicar sin engañar: comprobar que lo que enseña la ficha es verdad (calibración de «¿cuál
  antes?», estabilidad de los factores, cobertura de la banda y del cono de la FVC).

## De qué estamos orgullosos

- Un modelo **sencillo, explicable y mejor que el publicado** en los mismos pacientes.
- Un **paper** de 6 páginas con todas las cifras trazables a un informe; el resumen, la
  introducción, la discusión y las limitaciones los ha revisado un médico.
- Una herramienta pensada como trabaja una unidad de ELA, que **respeta la decisión** de la persona.

## Qué hemos aprendido

Que en medicina un buen C-index no basta: importa si el aviso llega mientras aún se puede actuar,
si los porcentajes son de fiar y si el médico entiende por qué. Y que los datos de ensayos no son la
consulta: hay que decir los límites antes de que los pregunten.

## Próximos pasos

- Validar y recalibrar con pacientes de la consulta (Bellvitge, Girona); la app ya lo permite.
- Seguimiento en casa (EAT-10, peso semanal y, en el futuro, la voz: el cuestionario de VOC-ALS
  detecta la afectación de la deglución con AUC 0,84), modo accesible y medir el impacto (% de
  gastrostomías con FVC > 50 % antes y después).
- Añadir la frecuencia respiratoria y el pulso, que mejoran algo la VNI.
- Enviar el paper a PRO-ACT (lo exigen sus condiciones) y a una revista clínica.

**Atempo no decide: ayuda a decidir a tiempo.** Prototipo de investigación; no es un producto
sanitario.

## Hecho con

Python · pandas · lifelines · scikit-survival · scikit-learn · Streamlit · Plotly · SQLite · Gemini
(solo para redactar) · MareNostrum 5 · LaTeX

## Enlaces

- Código: https://github.com/fabianbirchh/atempo
- Paper: `paper/atempo_paper.pdf` · Presentación: `presentacion/atempo_presentacion.html`
