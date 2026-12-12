# 13 · Producto, explicabilidad y decisiones (revisión del 11/12)

> Detrás de cada fila de PRO-ACT hay una persona que en algún momento dejará de poder tragar o respirar sola.
> PEGasus solo vale la pena si ayuda a que **la conversación sobre la gastrostomía llegue a tiempo**, sin asustar
> y sin quitar la decisión a quien le corresponde. Este documento revisa la app con esa vara de medir y deja
> escritas las decisiones y las propuestas, priorizadas, con su tarea en GitHub.

## 0. Qué está en juego si nos equivocamos

| Error | Qué le pasa a la persona | Cómo lo evitamos |
|---|---|---|
| **Avisar tarde** (falso negativo) | Llega a la gastrostomía desnutrida o con la FVC < 50 %: el procedimiento es más arriesgado o ya no se puede hacer por endoscopia | El umbral del semáforo prioriza la sensibilidad (≥ 85 %), y la ventana segura y la regla de "la respiración llega antes" ponen el semáforo en amarillo aunque la deglución aún aguante |
| **Avisar pronto** (falso positivo) | Ansiedad, una conversación difícil antes de tiempo, quizá ocupar un hueco de endoscopia que otro necesitaba | El amarillo significa "abrir la conversación", no "operar". El rojo exige riesgo alto. La decisión es siempre humana |
| **Parecer más seguro de lo que es** | El equipo se fía de un número que no lo merece: datos incompletos o un paciente distinto a los de los ensayos | **Propuesta P0-4:** mostrar qué datos faltan y lo fiable que es la predicción |
| **Hablar como una máquina** | Un paciente lee "94 %" o "riesgo" sin contexto y se hunde | Las vistas de paciente y familia no muestran cifras por defecto, se centran en qué hacer y llevan a la conversación con el equipo |
| **Insistir cuando ya se decidió** | Una persona que ha rechazado la gastrostomía ve su ficha en rojo en cada visita | **Propuesta P0-5:** registrar la decisión y respetarla |

## 1. Para quién es, en qué momento y qué decide

| Persona | Momento | Qué necesita saber en 30 segundos | Qué decide |
|---|---|---|---|
| **Neuróloga** en la consulta de ELA (15-20 min) | Durante la visita, con el paciente delante | ¿Toca hablar hoy de la gastrostomía? ¿Por qué? ¿Qué ha cambiado? ¿Cuándo le vuelvo a ver? | Plantear la PEG, derivar a nutrición o neumología, fijar la próxima revisión |
| **Equipo multidisciplinar** (enfermería gestora de casos, nutrición, neumología, digestivo) | Reunión semanal de la unidad | ¿A quién se le cierra la ventana antes de la próxima visita? ¿Cuántas gastrostomías vienen? | Priorizar, reservar endoscopia o radiología |
| **Paciente** (a menudo con disartria, debilidad en las manos o fatiga) | Después de la visita, en casa, con calma | ¿Qué significa para mí? ¿Hay prisa? ¿Qué puedo preguntar? | Aceptar, pedir tiempo o rechazar: **es una decisión que depende de sus preferencias** |
| **Familia o cuidador** | En casa, cada día | ¿Qué tenemos que vigilar? ¿Cuándo llamamos? | Observar, acompañar y preparar preguntas |

**Decisión D1:** el **usuario principal es el equipo clínico**. Los textos para paciente y familia se generan para **dárselos en la consulta** (o imprimirlos); no son una app que la persona consulte sola. El motivo es que un pronóstico sin profesional al lado puede hacer daño, y el reto pide ayudar al neurólogo.

## 2. Revisión de la app actual (hallazgos)

Se recorrieron las 5 pantallas con los pacientes de demo.

| # | Hallazgo | Gravedad | Propuesta |
|---|---|---|---|
| H1 | **"Respiración antes que deglución: 94 %"** junto a "Sonda a 6 m: 2 %": se puede leer como "94 % de probabilidad de VNI". Es una probabilidad **condicionada**: *si* llega uno de los dos en 12 meses, cuál llega antes | 🔴 Alta | P0-1 |
| H2 | **"Subescala bulbar = 10 → aumenta el riesgo"**: suena contradictorio (10/12 es bastante bueno). La explicación se mide frente a la media de entrenamiento, que no se muestra | 🔴 Alta | P0-2 |
| H3 | **Factores repetidos**: "FVC = 65" y "FVC mínima = 65" son lo mismo dicho dos veces | 🟡 Media | P0-2 |
| H4 | **Los datos que faltan no se ven**: si no hay FVC o peso, el modelo usa un valor típico y nadie se entera | 🔴 Alta | P0-4 |
| H5 | **No hay incertidumbre**: "≈ 7 meses" o "22 %" se muestran como exactos | 🟡 Media | P0-4 (nivel de confianza) y P2-4 (intervalos) |
| H6 | **No se dice qué ha cambiado** desde la visita anterior, solo los deltas de riesgo | 🟡 Media | P0-3 |
| H7 | **La ficha es una página muy larga**: la explicación y el simulador quedan muy abajo | 🟡 Media | P0-6 |
| H8 | **Las líneas verticales del gráfico de riesgo** (3, 6 y 12 meses) no están rotuladas | 🟢 Baja | P0-6 |
| H9 | **No hay dónde registrar la decisión** (planteada, aceptada, pospuesta o rechazada) | 🔴 Alta | P0-5 |
| H10 | **El control de la ventana segura** cambia la ficha pero no la lista de pacientes (incoherente) | 🟢 Baja | P0-6 |
| H11 | **Lenguaje**: la vista familia dice "si se despierta cansado" (masculino genérico) | 🟢 Baja | P0-6 |
| H12 | **No hay ningún criterio clínico "de guía"** al lado del modelo: el equipo tiene que fiarse solo del modelo | 🔴 Alta | P0-0 |
| H13 | **La vista del paciente nunca enseña cifras**, aunque haya personas que las quieren | 🟡 Media | P1-3 |

Lo que **funciona bien** y se mantiene: el semáforo con un mensaje accionable, la máquina del tiempo, la regla "la respiración llega antes", el simulador "¿y si…?", el narrador con control de cifras, la trazabilidad (cada predicción guarda la versión del modelo) y la promoción humana de modelos nuevos.

## 3. Principios de diseño

1. **Primero la acción, luego el número.** "Plantear la gastrostomía con antelación" va antes que "58 %".
2. **Dos llaves mejor que una.** Criterios de las guías (deterministas y auditables) **y** el modelo (anticipa). Si no coinciden, se dice.
3. **Cada cifra con su contexto:** frente a qué se compara, con qué datos y lo fiable que es.
4. **Explicar en lenguaje clínico, no estadístico:** dominios (deglución, respiración, nutrición, velocidad), no "β·(x − media)".
5. **Nada de cajas negras:** Cox penalizado, reglas visibles; el LLM solo redacta.
6. **La persona decide y la herramienta lo respeta.** Las decisiones se registran y el semáforo deja de insistir.
7. **Menos alertas, mejores alertas:** destacar solo los **cambios** de color; nada de avisos constantes.
8. **Accesible para la ELA:** pocas acciones, botones grandes, nada de escribir en las vistas de paciente, modo cuidador.
9. **Bilingüe (castellano y catalán) y en lectura fácil** para paciente y familia.
10. **Honestidad:** las limitaciones se ven en la pantalla, no solo en la documentación.

## 4. Decisiones (con su porqué)

| # | Decisión | Por qué | Alternativa descartada |
|---|---|---|---|
| D1 | El usuario principal es el equipo clínico; paciente y familia reciben textos **a través** del equipo | Un pronóstico sin acompañamiento puede hacer daño; el reto lo pide el neurólogo | App para que el paciente la consulte solo |
| D2 | **"Doble llave":** panel de criterios de las guías junto al modelo | Las guías (AAN/EFNS) indican gastrostomía con disfagia o pérdida de peso > 10 % (o IMC < 18,5) y recomiendan hacerla con **FVC > 50 %**. Son auditables y conocidas. El modelo aporta **anticipación** | Solo el modelo (difícil de confiar) o solo las reglas (llegan tarde, es justo el problema) |
| D3 | El paciente **no ve cifras por defecto**, pero puede pedirlas (pictograma de 100 personas, sin supervivencia) | Derecho a saber **y** a no saber. Los pictogramas se entienden mejor que los porcentajes | Mostrar siempre números u ocultarlos siempre |
| D4 | "Respiración antes" solo se muestra si hay riesgo real (N o R ≥ 20 % a 12 meses) y con otra etiqueta | Evita leer una probabilidad condicionada como absoluta (H1) | Dejarla como está |
| D5 | Explicaciones **frente al "paciente típico en el mismo momento de la enfermedad"**, agrupadas por dominio y sin duplicados | Es como razona un clínico: "peor de lo esperado para su estadio" | Contribuciones frente a la media global (H2) |
| D6 | **Confianza visible** (alta, media o baja) según los datos que faltan, el parecido con los pacientes de entrenamiento y la calibración de su subgrupo | Un número sin contexto da una falsa seguridad (H4, H5) | Intervalos bootstrap por paciente (más caros: P2) |
| D7 | **Registrar la decisión** del equipo y la persona. Si rechaza, el semáforo pasa a ⚪ "decisión registrada" y solo vuelve a avisar si cambia algo importante | Respeto a la autonomía. Además, sirve de dato para aprender | Seguir mostrando rojo |
| D8 | Proponer la **próxima revisión** (en semanas) según la ventana y la velocidad de cambio | Es la acción más útil cuando aún no toca decidir: no perder la ventana entre visitas | Revisión fija cada 3 meses |
| D9 | Vista de **unidad con la carga esperada de gastrostomías** | Responde a la preocupación de la presentación: no ocupar huecos sin necesidad y no llegar tarde | Solo lista individual |
| D10 | El modelo de voz (VOC-ALS) **no entra en el producto**; queda como línea futura de seguimiento en casa | Una sola visita por persona: no permite predecir cuándo | Meterlo en el semáforo |
| D11 | Nunca mostrar supervivencia ni muerte en las vistas de paciente y familia | Fuera del alcance del reto y de una herramienta de este tipo | — |
| D12 | El LLM sigue siendo opcional: plantillas por defecto | Para la demo, fiabilidad antes que fluidez | LLM obligatorio |

## 5. Propuestas priorizadas

**Criterio:** ¿ayuda a que la conversación llegue a tiempo o a que se entienda mejor? ¿Cabe en el tiempo? Las P0 son para la demo (sábado por la tarde). Las P1, si sobra tiempo. Las P2 son líneas futuras que se cuentan pero no se construyen.

### P0 · Imprescindibles (sábado)

- **P0-0 ([#20](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/20)) · Panel "Criterios de las guías" (doble llave).** Cuatro casillas calculadas con los datos de la visita:
  - disfagia (ítem 3 ≤ 2);
  - pérdida de peso ≥ 10 % desde la primera visita;
  - IMC < 18,5;
  - FVC > 50 % ("aún es seguro hacerla por endoscopia").

  Debajo, una frase que cruza guías y modelo, por ejemplo: *"Las guías aún no lo indican, pero el modelo prevé que la FVC baje del 50 % en ~7 meses"*. **Hecho cuando** el panel sale en la ficha y en el informe del médico, y los umbrales están en `config.py`, citando la fuente.
- **P0-1 ([#21](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/21)) · Arreglar "Respiración antes" (H1, D4).** Etiqueta nueva: *"Si aparece uno de los dos, ¿cuál antes?"*, con texto ("probablemente la respiración, 94 de cada 100") y oculta si el riesgo es bajo.
- **P0-2 ([#22](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/22)) · Explicaciones clínicas (H2, H3, D5).**
  - Cada factor con su valor y la referencia: *"Subescala bulbar 10/12 · lo típico a los 24 meses: 11"*.
  - Agrupadas por dominio (deglución, respiración, nutrición, velocidad).
  - Sin duplicados: FVC y FVC mínima se unen.
  - Una barra con la fuerza de cada factor.
- **P0-3 ([#23](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/23)) · "¿Qué ha cambiado desde la última visita?" (H6).** Los 2-3 cambios que más han movido el riesgo, por ejemplo *"FVC 78 → 65 (−13)"* o *"Deglución 4 → 3"*, junto a los deltas.
- **P0-4 ([#24](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/24)) · Datos que faltan y confianza (H4, D6).**
  - Una etiqueta "⚠️ Sin FVC en esta visita: se ha usado un valor típico".
  - Un indicador de confianza (alta, media o baja): datos completos + parecido con los pacientes de entrenamiento + C-index de su subgrupo.
- **P0-5 ([#25](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/25)) · Registrar la decisión (H9, D7).** Opciones:
  - no planteada;
  - planteada (en conversación);
  - aceptada (pendiente de fecha);
  - pospuesta, con fecha de revisión;
  - rechazada por la persona;
  - realizada.

  Se muestra en la lista y en la ficha. Si fue rechazada, semáforo ⚪ con el texto *"Decisión registrada: la persona prefiere no hacerla (fecha). Revisar si cambia la situación"*.
- **P0-6 ([#26](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/26)) · Pulido de la ficha (H7, H8, H10, H11, D8).**
  - Pestañas: **Resumen · Evolución · Por qué · Explicar · Simular**.
  - Rotular 3, 6 y 12 meses en el gráfico.
  - El umbral de la ventana también recalcula la lista.
  - Lenguaje neutro.
  - **Próxima revisión recomendada:**
    - ≤ 4 semanas si la ventana es ≤ 3 meses o el semáforo es rojo;
    - 6-8 semanas si es amarillo;
    - 12 semanas si es verde.

### P1 · Si hay tiempo (sábado noche como muy tarde)

- **P1-1 ([#27](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/27)) · Vista de unidad: "La semana que viene".**
  - Carga esperada de gastrostomías a 3 meses (suma de probabilidades, con intervalo).
  - Lista de *"ventana que se cierra antes de su próxima visita"*.
  - Cambios de color desde la última reunión.

  Sirve para reservar endoscopia o radiología a tiempo.
- **P1-2 ([#28](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/28)) · "Pacientes como este".** Los 50 pacientes de entrenamiento más parecidos en esa visita: qué les pasó en 12 meses (banda de trayectorias de FVC y deglución). Es una explicación basada en casos, muy natural para un clínico. La demo usa pacientes sintéticos.
- **P1-3 ([#29](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/29)) · Hoja para llevarse a casa (PDF de una página, en castellano o catalán, en lectura fácil).**
  - Qué es la gastrostomía y por qué se habla ahora.
  - *"Lo que me importa"* (comer por boca, evitar ingresos, mantener el peso…).
  - Preguntas para la próxima visita.
  - Señales a vigilar.
  - Pictograma opcional si la persona quiere números (D3).
- **P1-4 ([#30](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/30)) · Subgrupos y equidad.** C-index y calibración por sexo, edad (< 65 / ≥ 65) e inicio bulbar o espinal, en la pantalla 🧠 Modelo. Si un subgrupo va peor, se dice. También alimenta la "confianza" de P0-4.

### P2 · Líneas futuras (se cuentan en la demo y en Devpost) · [#31](https://github.com/fabianbirchh/bitsxmarato-pegasus/issues/31)

- **P2-1 · Cono de la FVC:** proyectar la FVC de cada paciente con su incertidumbre (modelo mixto) y marcar cuándo cruza el 50 %. Es una ventana segura alternativa, muy intuitiva. Hay que validarla en PRO-ACT frente a la definición actual (P(VNI) ≥ 25 %).
- **P2-2 · Seguimiento en casa entre visitas:** EAT-10 (10 preguntas, validado en ELA para cribar disfagia), peso semanal y, en el futuro, la voz. Si empeora, **avisa a enfermería, no al paciente**, para adelantar la visita. Lo apoya nuestro análisis de VOC-ALS: el cuestionario de voz detecta la deglución afectada (AUC 0,84).
- **P2-3 · Modo accesible y modo cuidador:**
  - botones grandes;
  - respuestas sí/no;
  - compatible con lectores de pantalla y con control por la mirada;
  - el cuidador puede rellenar en nombre de la persona.
- **P2-4 · Intervalos de incertidumbre por paciente** (bootstrap del modelo) en las curvas de riesgo.
- **P2-5 · Aprender de las decisiones:** con las decisiones registradas (P0-5) y los resultados, medir si las PEG se hacen con FVC > 50 % antes y después de usar PEGasus. Es el indicador de impacto real.

## 6. Ideas descartadas a propósito

- **Predecir la supervivencia** o mostrar "meses de vida": no es el reto y haría daño.
- **Notificaciones automáticas al paciente:** sin profesional al lado, no.
- **Deep learning de extremo a extremo:** menos explicable y sin ganancia probada con este tamaño de datos.
- **Un chatbot que "aconseje":** el LLM solo redacta lo que dice el modelo.
- **Gamificación o puntuaciones para el paciente:** no encaja con la gravedad del tema.

## 7. Revisión del modelo: riesgos y qué haremos

| Riesgo | Qué haremos | Cuándo |
|---|---|---|
| Pacientes de ensayo ≠ pacientes de la consulta (más jóvenes, menos bulbares) | Recalibración con datos locales (ya existe); decirlo como limitación | Demo |
| Eventos deducidos de la escala y por intervalos (± 1 mes) | Regla de confirmación (hecho); limitación declarada | Hecho |
| "Ventana segura" = P(VNI) ≥ 25 % es un supuesto | Ajustable (hecho); comparar con la proyección de FVC < 50 % (P2-1) | Futuro |
| Probabilidad condicionada malinterpretada | P0-1 | Sábado |
| Datos que faltan imputados sin avisar | P0-4 | Sábado |
| Rendimiento desigual entre subgrupos | P1-4 | Sábado |
| Métricas sintéticas optimistas | Entrenar y evaluar con PRO-ACT (paso 5.5), también con la sensibilidad de R | Sábado por la mañana |

## 8. Cómo encaja en la demo (3 minutos)

1. **El problema, con una persona:** el caso C real (sin identificarlo): la FVC cae al 41 % en el mes 4, VNI en el mes 6 y la deglución no falla hasta el mes 15. *"Si esperamos a que no pueda tragar, llegamos tarde"*.
2. **La ficha:** semáforo amarillo, doble llave (*"las guías aún no lo indican; el modelo sí"*), qué ha cambiado, confianza.
3. **Máquina del tiempo:** en la visita 2, PEGasus ya habría avisado.
4. **Explicar para el paciente:** el mismo mensaje, humano, y la hoja para llevarse a casa.
5. **Registrar la decisión:** "pospuesta, revisar en 6 semanas"; la lista lo respeta.
6. **Unidad:** "3 gastrostomías esperadas en 3 meses" (si da tiempo).
7. **Rigor:** C-index y calibración con PRO-ACT frente a Lizio, y las limitaciones dichas con claridad.

## 9. Preguntas abiertas (para el IDIBELL si hay ocasión)

1. ¿Usan la FVC > 50 % como límite para la PEG endoscópica, o la RIG (gastrostomía radiológica) cambia ese límite en Bellvitge?
2. ¿Qué intervalo de revisión usan hoy y cuánto podrían adelantarlo?
3. ¿Les sería útil la vista de unidad para reservar endoscopia?

---

**Fuentes de los criterios clínicos:**
- AAN/EFNS, resumido en [Cambridge Core](https://www.cambridge.org/core/product/674C229EE4A6D7FC59ACEDCC1D34A460/core-reader).
- [Momento de la PEG en ELA (PMC10965990)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10965990/): pérdida de peso > 10 % o deglución ≤ 2.
- [Revisión sobre la FVC y la PEG (PMC6210317)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6210317).
- EAT-10 en ELA: [PMC10294270](https://pmc.ncbi.nlm.nih.gov/articles/PMC10294270) y [PMC4688134](https://pmc.ncbi.nlm.nih.gov/articles/PMC4688134).

Son **orientativos** y se configuran en `config.py`. La evidencia sobre el momento exacto de la PEG es limitada, y por eso tiene sentido una herramienta que anticipe.
