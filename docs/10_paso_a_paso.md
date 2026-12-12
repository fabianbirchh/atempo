# 10 · Paso a paso

El código ya está en el repo (commit `d95226c`), pero **lo vamos a recorrer paso a paso**: en cada paso lo entendemos, lo probamos, lo ajustamos y solo entonces pasamos al siguiente.

**Cómo usar esta hoja:**
- Un paso cada vez, en orden. Cada uno tiene **qué hacemos**, **dónde está** y **cuándo está hecho**.
- Cuando un paso está hecho, marcad la casilla `[x]` y haced commit.
- Si en un paso decidimos cambiar algo, se cambia ahí y no se avanza hasta que funcione.
- Todos los pasos se pueden hacer con los datos **sintéticos**. Los pasos con 🔒 usan los **reales** de PRO-ACT: solo en local y sin subir nada (la organización autorizó (11/12) usar IA para analizar los datos, revisando y comprobando los resultados).

---

## Paso 0 · Tener claro qué resolvemos

- [ ] **0.1 La pregunta.** Para cada paciente y en cada visita: ¿cuándo necesitará sonda (N) y cuándo VNI (R)? ¿Cuál llegará antes?
  - Por qué importa: si la respiración falla antes, la gastrostomía se vuelve arriesgada. Hay que hacerla dentro de la "ventana segura".
  - Dónde: [01_reto.md](01_reto.md) y [09_novedades_slack.md](09_novedades_slack.md).
  - Hecho cuando: todo el equipo lo explica en 30 segundos.
- [ ] **0.2 Las definiciones.**
  - N = ítem 3 ≤ 1, o se puntúa el ítem 5b.
  - R = ítem 12 ≤ 3.
  - El fallecimiento es un evento que compite con los dos.

  Hecho cuando: el IDIBELL las confirma o nos dice qué cambiar (tarea #12).
- [ ] **0.3 Las 6 preguntas del mentor** sobre sesgos. Dónde: README. Hecho cuando: sabemos responder cada una con nuestras palabras.

## Paso 1 · Los datos

- [ ] **1.1 Entorno.** `pip install -r requirements.txt` y luego `pytest -q`. Hecho cuando: 11 tests en verde en cada portátil.
- [ ] **1.2 Datos sintéticos.** Abrir `data/synthetic/` y ver las tablas (ALSFRS, FVC, peso, datos demográficos, historia, fallecimiento). Hecho cuando: sabemos qué es cada columna.
- [x] **1.3 🔒 Datos reales en local.** ✅ 11/12: cargados en `data/raw/`; las 7 tablas ✅ tras corregir FVC en litros, SVC e inicio bulbar. Ver [11_datos_reales.md](11_datos_reales.md).
- [x] **1.5 Decisiones sobre los datos reales.** ✅ 11/12: tomadas y justificadas, con análisis de sensibilidad donde había duda. Ver [11_datos_reales.md §6](11_datos_reales.md).
- [x] **1.6 Revisar a mano pacientes reales.** ✅ 11/12: comprobaciones sobre todo el dataset + 8 pacientes de perfiles distintos. Se encontraron eventos falsos por valores aislados → regla de confirmación. Ver [11_datos_reales.md §7](11_datos_reales.md).
- [ ] **1.4 Limpieza.** Leer `load.py`:
  - escala antigua frente a revisada;
  - FVC en % del teórico;
  - peso en kg;
  - valores imposibles fuera.

  Hecho cuando: entendemos cada transformación y estamos de acuerdo.

## Paso 2 · Los eventos

- [ ] **2.1 Detectar N, R y fallecimiento** con `src/pegasus/events.py`. Hecho cuando: `pytest tests/test_events.py` pasa. Ese test compara nuestra detección con la "verdad" de los sintéticos.
- [x] **2.2 🔒 Contar en datos reales.** ✅ 11/12: N nuevas 1.594, R nuevas 1.493, ambas 555 (la respiración antes en 250, la deglución en 150). Ver [11_datos_reales.md](11_datos_reales.md).
- [ ] **2.3 Eventos de "necesidad"** (pérdida de peso ≥ 10 %, FVC < 50 %). Decidir si los usamos como análisis secundario. Hecho cuando: hay una decisión tomada.

## Paso 3 · Las variables (sin mirar al futuro)

- [ ] **3.1 Entender el *landmarking*.** Cada visita es un punto de predicción que solo usa datos hasta ese día. Dónde: `src/pegasus/features.py`. Hecho cuando: entendemos por qué así no hay trampa y el test `test_no_future_leakage` pasa.
- [ ] **3.2 Revisar las 24 variables candidatas** (edad, inicio bulbar, ΔFS, subescalas, FVC, peso, pendientes…).
  - No usamos el ítem que define el evento: el 5b para N y el 12 para R.
  - Hecho cuando: el equipo, y si puede el IDIBELL, está de acuerdo con la lista.
- [ ] **3.3 Partición por paciente**: 80 % para entrenar y 20 % para probar. Ningún paciente está en las dos. Test: `test_split_is_by_patient`.

## Paso 4 · Los modelos (de lo simple a lo complejo)

- [ ] **4.1 Línea base:** ΔFS + inicio bulbar. Es el número a batir. Hecho cuando: tenemos su C-index.
- [ ] **4.2 Lizio 2026:** aplicar la fórmula publicada tal cual (edad, subescala bulbar, FVC). Hecho cuando: tenemos su C-index en nuestros datos (validación externa).
- [ ] **4.3 Modelo principal:** Cox por causa con LASSO, que elige las variables por sí solo. Dónde: `src/pegasus/models.py`. Hecho cuando: sabemos qué variables elige y qué significa cada hazard ratio.
- [ ] **4.4 Probabilidad de que la respiración llegue antes que la deglución, y ventana segura.**
  - Hecho cuando: entendemos cómo se calcula la ventana: meses hasta que el riesgo de VNI llega al 25 %.
  - Lo decidimos nosotros: **¿25 % es razonable? Preguntarlo al IDIBELL.**

## Paso 5 · Evaluar como en medicina (no *accuracy*)

> 🧠 **Antes de entrenar con datos reales:** decisiones M1-M12 y registro de experimentos en [15_decisiones_modelo.md](15_decisiones_modelo.md).

- [ ] **5.1 Discriminación:** C-index y AUC a 3, 6 y 12 meses. Responde a: ¿ordena bien quién va antes?
- [ ] **5.2 Calibración:** cuando dice 30 %, ¿pasa en el 30 % de los casos? Se mira con el gráfico de calibración.
- [ ] **5.3 Utilidad clínica:** con la curva de decisión, ¿usar el modelo es mejor que intervenir a todos o a nadie?
- [ ] **5.4 Umbral del semáforo:** se elige en entrenamiento para tener sensibilidad ≥ 85 % (preferimos no dejarnos a nadie) y se mide en prueba la sensibilidad, la especificidad y los valores predictivos (VPP y VPN).
- [ ] **5.5 🔒 Entrenar con datos reales** (y la sensibilidad `--r-def item12_or_fvc`): `python tools/train.py --data raw --tune --promote`. Hecho cuando: tenemos la tabla de resultados reales, que es agregada y se puede compartir.

## Paso 6 · La app del médico (pantalla a pantalla)

`streamlit run app/app.py`. Al principio trae 40 pacientes de demo sintéticos.

- [ ] **6.1 📋 Pacientes:** lista ordenada por urgencia, con el semáforo.
- [ ] **6.2 🧑‍⚕️ Ficha:** evolución, curvas de riesgo, ventana segura y "¿por qué?".
- [ ] **6.3 ➕ Nueva visita:** al guardar, el pronóstico se recalcula con toda la historia.
- [ ] **6.4 👤 Nuevo paciente:** solo con un alias, nunca datos identificativos.
- [ ] **6.5 🧠 Modelo:** métricas, gráficos y variables.

Hecho cuando: cada pantalla se entiende y la hemos probado nosotros. Apuntad lo que haya que cambiar.

### 6.b · Mejoras de producto y explicabilidad (revisión del 11/12)

> 📅 Reparto por persona y horario del sábado: [14_plan_sabado.md](14_plan_sabado.md).

Detalle y porqués en [13_producto_explicabilidad.md](13_producto_explicabilidad.md). Orden recomendado para el sábado por la tarde, después de entrenar con datos reales:

- [ ] **6.4 Doble llave: criterios de las guías junto al modelo** ([#20](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/20)).
- [ ] **6.5 «Respiración antes» sin malentendidos** ([#21](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/21)).
- [ ] **6.6 Explicaciones clínicas** con referencia, por dominios y sin duplicados ([#22](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/22)).
- [ ] **6.7 «¿Qué ha cambiado?»** ([#23](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/23)).
- [ ] **6.8 Datos que faltan y confianza** ([#24](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/24)).
- [ ] **6.9 Registrar la decisión y respetarla** ([#25](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/25)).
- [ ] **6.10 Pestañas en la ficha y próxima revisión recomendada** ([#26](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/26)).
- [ ] *Si sobra tiempo:* vista de unidad ([#27](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/27)), pacientes como este ([#28](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/28)), hoja para casa ([#29](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/29)), subgrupos ([#30](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/30)).

## Paso 7 · Explicar el resultado

- [ ] **7.1 Plantillas** para médico, paciente y familia, en castellano o catalán. Dónde: `src/pegasus/explain.py`. Hecho cuando: los textos nos parecen correctos y humanos, idealmente revisados por el IDIBELL.
- [ ] **7.2 (Opcional) Narrador con Gemini:** poner `GEMINI_API_KEY` en `.env` y `LLM_PROVIDER=gemini`. Recibe solo la salida del modelo y no puede inventarse cifras. Hecho cuando: redacta bien y, si falla, salen las plantillas.

## Paso 8 · Extras (solo si todo lo anterior está hecho)

- [ ] **8.1 Máquina del tiempo:** en la ficha, ver qué habría dicho el modelo en una visita antigua.
- [ ] **8.2 Simulador "¿y si…?":** cambiar el ítem 3, la FVC o el peso y ver cómo se mueve el pronóstico.
- [x] **8.4 Voz (VOC-ALS):** ✅ 11/12: análisis hecho, ver [12_voz_voc_als.md](12_voz_voc_als.md). El cuestionario de voz detecta la afectación de la deglución (AUC 0,84) → idea de producto.
- [ ] **8.3 Modelo adaptativo:** entrenar un candidato, pasar la puerta de calidad y promoverlo o volver atrás.

## Paso 9 · Demo y entrega (domingo antes de las 12:00)

- [ ] **9.1 Elegir 1–2 pacientes de demo** que cuenten la historia (por ejemplo, el semáforo pasa a rojo porque la respiración llega antes).
- [ ] **9.2 Diapositiva de resultados:** línea base frente a Lizio frente a PEGasus, con calibración.
- [ ] **9.3 Guion de 3 minutos y ensayarlo tres veces.** Cada uno explica su parte (datos, modelo, app).
- [ ] **9.4 Vídeo de respaldo** por si algo falla en directo.
- [ ] **9.5 Devpost** (obligatorio) y **repo público**, sin datos reales.

---

## Estado

| Paso | Código | Revisado por el equipo |
|---|---|---|
| 0 · Qué resolvemos | — | ⬜ |
| 1 · Datos | ✅ sintéticos y reales · decisiones · revisión a mano | ⬜ |
| 2 · Eventos | ✅ contados en reales | ⬜ |
| 3 · Variables | ✅ | ⬜ |
| 4 · Modelos | ✅ | ⬜ |
| 5 · Evaluación | ✅ (sintéticos) | ⬜ · 🔒 reales pendientes |
| 6 · App | ✅ base · ⬜ mejoras 6.b (#20-#26) | ⬜ |
| 7 · Explicación | ✅ plantillas | ⬜ · Gemini opcional |
| 8 · Extras | ✅ (voz analizada) | ⬜ |
| 9 · Demo y entrega | — | ⬜ |
