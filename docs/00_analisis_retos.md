# bitsxLaMarató 2026 — Análisis de los retos

Fuente: https://www.fib.upc.edu/ca/la-marato (leído el 11/12/2026, incluidas las pestañas ocultas "Punt de vista tecnològic / salut" y las bases).

## Datos clave del evento

- **Tema:** enfermedades neurodegenerativas y neuromusculares.
- **Fechas:** vie 11 dic (17:00 registro, 18:00 presentación de retos, 19:00 empieza el hacking) → dom 13 dic (12:00 fin del hacking, 13:30 DemoFair).
- **Lugar:** presencial, Campus Nord UPC. Cada noche se cierra a las 23:00 (no hay noche en vela allí).
- **Equipos:** 1–4 personas. **Premio:** 100 € al mejor proyecto de cada reto.
- **Créditos:** hasta 2 ECTS (FIB) si participas presencialmente, subes el proyecto a **Devpost** y lo defiendes en la DemoFair.
- **Se permite** traer la idea pensada de antes y empezar a trabajar antes (FAQ), pero el jurado solo valora lo construido durante la hackathon.

### ⚠️ Reglas que importan
- **IA:** "Teams may use AI as a help, but not to directly generate the final code… the entire team should understand the code". La organización desaconseja su uso. → Usar IA para entender, planificar, depurar y documentar; el código final lo escribís vosotros.
- **Criterios de evaluación (peso igual):** Tecnología · Idea e innovación · Aprendizaje. Extra por **diseño y usabilidad**. No puntúan calidad del código ni el pitch → **demo funcionando > diapositivas**.

---

## Reto 1 — Comer y respirar con seguridad: ¿cuándo hacer la gastrostomía en la ELA?
**Propone:** IDIBELL

**Problema.** En la ELA empeoran a la vez la deglución (disfagia → desnutrición, aspiración) y la respiración. La gastrostomía debe ponerse *antes* de que la función respiratoria caiga demasiado (si no, la intervención es arriesgada). Hay que predecir, por paciente, **cuándo necesitará la gastrostomía** y **si la respiración se deteriorará antes**.

**Qué piden (técnico):**
1. Predecir a partir de datos de consulta (ALSFRS-R, peso, función respiratoria/FVC) cuándo aparecerán problemas nutricionales serios.
2. Predecir cuándo la respiración cumplirá criterios de ventilación no invasiva (VNI) y si eso ocurre antes que lo nutricional → adelantar gastrostomía.
3. **Actualizar la predicción en cada visita** con toda la historia acumulada.
4. Presentarlo de forma comprensible (app / dashboard / visualización) para neurólogo, paciente y familia.
- Vale estadística, ML, IA… Buen punto de partida: reproducir un modelo publicado (Lizio et al., 2026) y mejorarlo. Soluciones parciales bienvenidas (solo visualizar la evolución ya es un gran paso).

**Datos:**
- **PRO-ACT** (ensayos clínicos de ELA, miles de pacientes longitudinales: ALSFRS-R, peso, FVC, ventilación, supervivencia). Fechas de gastrostomía/VNI no explícitas, se derivan de ítems de ALSFRS-R (la organización ayuda). **Registro individual gratuito que tarda días** → probablemente ya tarde si no lo pedisteis.
- **VOC-ALS** (voz de pacientes con ELA, registro en Synapse) — la voz como señal de afectación bulbar.
- Cualquier otro dataset abierto citando el origen. Se puede pedir info a la organización antes.

**Enfoque técnico natural:** análisis de supervivencia con **riesgos competitivos** (evento nutricional vs. evento respiratorio), modelos conjuntos longitudinales‑supervivencia, o modelos mixtos de trayectoria de ALSFRS-R/FVC/peso + predicción dinámica ("landmarking") que se reactualiza en cada visita.

**Valoración:** el reto con más peso clínico y científico. Riesgo principal: **acceso a datos** (PRO-ACT tarda). Sin datos reales habría que usar datos sintéticos calibrados con literatura. Ideal para un equipo con perfil de data science/estadística.

---

## Reto 2 — "Demà, millor" (Mañana, mejor)
**Propone:** Hospital del Mar

**Problema.** En esclerosis múltiple (y potencialmente ELA u otras) los síntomas fluctúan de forma impredecible (fatiga, etc.), dificultando planificar la vida. Además existe un **coste oculto** (terapias, desplazamientos, adaptaciones, cuidados) que asumen las familias mientras esperan ayudas de discapacidad/dependencia.

**Qué piden (técnico) — prototipo de app móvil:**
1. **Registro ágil (<30 s/día)** de síntomas, fatiga, sueño, estrés, actividad física, con **gamificación** para adherencia.
2. **Datos ambientales automáticos:** temperatura, humedad, presión atmosférica, cambios bruscos de temperatura.
3. **Predicción personalizada e interpretable:** riesgo de síntomas + qué factores contribuyen (explicabilidad).
4. **Módulo de coste oculto:** gastos, fechas de solicitud/resolución de ayudas, coste asumido antes de recibirlas.
5. **Privacidad:** consentimiento explícito y granular, protección de datos de salud, diseño orientado a investigación.
- Datos: **sintéticos calibrados** con literatura + datos abiertos (Floodlight Open, meteorología histórica — p. ej. Open‑Meteo, AEMET).

**Valoración:** el reto **más "producto"** y el más completo de construir en un fin de semana sin depender de datos de acceso restringido. Encaja muy bien con los criterios (diseño/usabilidad suman). Puntos diferenciales: UX de registro de verdad en <30 s, modelo explicable (p. ej. modelo por persona + SHAP / regresión interpretable), y el módulo de coste oculto, que casi nadie hará bien. Perfil ideal: mobile/frontend + algo de ML.

---

## Reto 3 — Plan Better, Research Better
**Propone:** Hospital de Sant Pau

**Problema.** Participar en estudios/ensayos de Alzheimer implica muchas pruebas (visitas, evaluaciones neuropsicológicas, analíticas, imagen, punciones lumbares…), cada una con duración, requisitos previos, incompatibilidades y disponibilidades. Planificarlo mal carga al paciente.

**Qué piden (técnico):**
- Datos **sintéticos facilitados por la organización**: características del participante, pruebas, duración, disponibilidades, prerequisitos, incompatibilidades.
- Generar una **ruta/agenda eficiente** y, idealmente, **replanificar ante imprevistos**.
- Técnicas abiertas: scheduling, optimización, IA, visualización, recomendación, diseño de interfaces. Buscan algo funcional, comprensible y adaptable a distintos circuitos.

**Objetivo salud:** agrupar pruebas en la misma visita, reducir esperas y desplazamientos, anticipar requisitos (p. ej. ayuno), mejorar comunicación con el participante y la coordinación de recursos del equipo investigador.

**Enfoque técnico natural:** modelar como problema de **satisfacción de restricciones / scheduling** (Google OR-Tools CP-SAT es perfecto): variables = inicio de cada prueba; restricciones = disponibilidad de salas/profesionales, precedencias, separación mínima entre pruebas incompatibles, ventanas del paciente; objetivo = minimizar nº de visitas/desplazamientos y tiempo de espera. Replanificación incremental fijando lo ya hecho. Frontend tipo calendario/Gantt para coordinador y vista simple para el paciente.

**Valoración:** el reto **más acotado y "ganable"**: datos proporcionados, problema bien definido, resultado demostrable en vivo (meter un imprevisto y ver cómo se reajusta). Perfil ideal: algoritmia/optimización + frontend.

---

## Reto 4 — MuscleDecode: descifrando la resonancia muscular en niños con enfermedades neuromusculares raras
**Propone:** Vall d'Hebron

**Problema.** Las enfermedades neuromusculares dejan patrones en la RM muscular (infiltración grasa, atrofia, inflamación) que ayudan al diagnóstico, pero reconocerlos requiere mucha experiencia; hay cientos de enfermedades raras.

**Qué piden (técnico)** — una herramienta que, sobre RM muscular pediátrica:
1. **Reconozca estructuras musculares** (segmentación de músculos/grupos).
2. **Detecte anomalías** en señal T1 (infiltración grasa / atrofia) — escalas tipo Mercuri.
3. **Identifique patrones**: qué músculos afectados y cuáles preservados.
4. **Genere descripciones automáticas** en un informe estructurado en lenguaje médico comprensible.
5. **Compare** con descripciones existentes (literatura / casos).
- Visión por computador, imagen médica, ML, IA generativa… **No hay que resolverlo todo**: se puede elegir una parte.

**Valoración:** el reto **técnicamente más vistoso** (encaja con "Tecnología: wow"), pero el más arriesgado: la página **no menciona dataset**; habrá que preguntar a la organización/Vall d'Hebron qué imágenes darán. Si dan pocas imágenes sin etiquetar, la segmentación con DL en 40 h es difícil; alternativa realista: segmentación semiautomática o con modelos preentrenados (p. ej. TotalSegmentator tiene músculos), puntuación de grasa por intensidad T1 por músculo, y un LLM que convierta la tabla "músculo → grado" en informe y la compare con patrones publicados (pipeline tipo RAG sobre artículos). Perfil ideal: visión por computador / imagen médica.

---

## Novedades de las presentaciones en directo (11/12, grabación)

Lo que se dijo en la sala y **no estaba en la web**:

### Reto 1 — ELA (Alejandro Caravaca, neurólogo, IDIBELL / H. Bellvitge)
- **Datos resueltos:** si no os registrasteis en PRO-ACT, **hablad con ellos y os dan los datos**. Desaparece el riesgo principal.
- Cómo definir los eventos a partir de la ALSFRS-R (12 ítems, 4 dominios):
  - **Ítem 3 (deglución) ≤ 1** → ya necesita sonda para alimentarse → **evento nutricional**.
  - **Ítem 5: pasa de 5a a 5b** → ya lleva gastrostomía.
  - **Ítem 12 ≤ 3** → ya usa ventilación no invasiva → **evento respiratorio**.
  - **Ítems 10 (disnea) y 11 (ortopnea)** → síntomas que suelen indicar la ventilación (sirven como predictores tempranos).
- Insistió en que la herramienta sirva **también al paciente** para que decida informado, no solo al neurólogo.
- Enfoque: tiempo hasta el evento con **dos eventos en competencia** (nutricional vs. respiratorio), predicción que se actualiza en cada visita; la pendiente de caída de la ALSFRS-R suele ser de las variables más predictivas.

**Enlaces de datos (comprobados el 11/12):**
- PRO-ACT: https://ncri1.partners.org/ProACT → pestaña *Data*. Pide registro e inicio de sesión. 13.717 pacientes; tablas ALSFRS(R) (9.751 pacientes), FVC (9.428), Demographics, Vitals, Death Data, ALS History, Riluzole, Lab Data…
- VOC-ALS: https://www.synapse.org/Synapse:syn53009474/files/ → README.txt, VOC-ALS.xlsx (datos clínicos y acústicos) y carpetas de audio (phonationA/E/I/O/U, rhythmKA/PA/TA). Pide cuenta de Synapse. 153 personas (102 con ELA), en una sola visita por persona.

### Reto 3 — Alzheimer, ensayos clínicos (Sant Pau)
- Concretan **3 necesidades**; se puede elegir una o varias:
  1. **Coordinación centralizada:** un centro de control para ver qué pasa en todos los ensayos.
  2. **Ayuda al profesional:** "hoy tengo a este paciente, con este nº de historia, y le toca revisar esto".
  3. **Reprogramación flexible** para el coordinador y el paciente: recordatorios, cancelaciones y cambios de cita que molesten lo mínimo a todos.
- Más complejidad que en la web: ventanas temporales estrictas, orden fijo, **brazos aleatorizados** (fármaco/placebo, dosis distintas) y **varios ensayos a la vez** en la misma unidad.
- **Datos sintéticos:** un antiamiloide, protocolo de **24 semanas, 10 participantes**.
- Requisitos: **flexible** (son pocos pacientes, una herramienta rígida no compensa) y **ampliable a protocolos futuros**. Formato libre: portal, asistente, app o una mezcla.
- Idea clave: **protocolo como datos** (JSON con visitas, pruebas, ventanas, dependencias y brazos), no metido en el código. Así, añadir un ensayo nuevo es cargar otro archivo.

### Reto 4 — MuscleDecode (Vall d'Hebron)
- **Empezar por las piernas** (la parte más fácil).
- **Los píxeles no son fiables:** la intensidad cambia según la máquina y el protocolo → normalizar dentro de cada imagen (comparar cada músculo con otros del mismo paciente), no usar valores absolutos.
- **"Segmentar no basta":** a veces la segmentación falla, así que no se puede depender solo de ella.
- Lo que quieren de verdad: de la imagen a una **descripción interpretable** y de ahí a un **diagnóstico propuesto y clínicamente justificado**, usando el conocimiento publicado (patrones por enfermedad).
- Muchas enfermedades raras con pocos casos cada una → un clasificador de caja negra lo tiene difícil. Lo defendible es **percepción (visión) + razonamiento (reglas/conocimiento)**, en la línea de VO + SBC/CLIPS.
- Siguen **sin mencionar el dataset** → preguntadlo.

### Reto 2 — Esclerosis múltiple (grupo de determinantes sociales y educación en salud, H. del Mar)
- **11.336 personas** en Cataluña. La revisión de la dependencia tarda **~6 meses**, y mientras tanto la familia paga.
- Factores de la fatiga: aumento de la temperatura corporal, dormir mal, estrés. **A cada persona le afectan de forma distinta** → el modelo tiene que ser individual.
- Tres usuarios: **paciente** (anticipar el día siguiente), **familia** (registro de costes para justificar ayudas), **profesional** (vista de cómo ha ido entre visitas y qué factores le afectan).
- Reto técnico real: **arranque en frío** → empezar con un modelo general de todos los pacientes y ajustarlo a cada persona cuando tenga registros (p. ej. regresión logística por usuario, que da "a ti te afecta sobre todo el sueño").

### Donativos
Objetivo de recaudación: **4004 €** (1001 << 2; el 1001 viene de "Milú" ≈ "mil u").

---

## Comparativa rápida

| Reto | Proponente | Tipo | Datos | Dificultad | Riesgo | Demo |
|---|---|---|---|---|---|---|
| 1. Gastrostomía ELA | IDIBELL | Predicción clínica / supervivencia | **Los dan ellos** (PRO-ACT) + VOC-ALS | Alta | Medio | Dashboard de trayectorias |
| 2. Demà, millor | Hospital del Mar | App móvil + ML explicable | Sintéticos + Floodlight + meteo | Media | Bajo | App muy demostrable |
| 3. Plan Better | Sant Pau | Planificación con restricciones + producto | Sintéticos (24 sem., 10 pacientes) | Media | Bajo | Planificador en vivo |
| 4. MuscleDecode | Vall d'Hebron | Visión + sistema basado en conocimiento | Desconocido (preguntar) | Alta | Alto (datos) | Muy vistosa si sale |

> ✅ **Decisión final del equipo (11/12): Reto 1, ELA y gastrostomía (IDIBELL)** → proyecto **PEGasus** (desde el 12/12, **Atempo**). Lo que sigue es el análisis previo a la decisión.

## Recomendación (actualizada tras las presentaciones)

- **Reto 2 (EM):** el que mejor encaja con experiencia en apps de seguimiento de hábitos. Riesgo bajo, demo fuerte y puntúa diseño y usabilidad. El diferencial está en el arranque en frío, en un modelo por persona explicable y en un módulo de costes bien hecho.
- **Reto 4 (resonancias):** el que mejor encaja con VO + SBC, y el más original técnicamente (percepción + reglas explicables). **Solo si confirman hoy que dan imágenes**; si no, descartadlo.
- **Reto 3 (Alzheimer):** sigue siendo el más "ganable" para un equipo de ingeniería (CP-SAT + vistas por rol + protocolo en JSON).
- **Reto 1 (ELA):** ya no tiene el problema de los datos; es buena opción si el equipo tiene a alguien fuerte en estadística o supervivencia.

## Próximos pasos

1. Preguntar a Vall d'Hebron qué imágenes dan (número, formato DICOM/NIfTI, si hay etiquetas o informes).
2. Elegir reto según el perfil del equipo (máx. 4).
3. Crear cuenta en Devpost y el repositorio desde el primer momento (necesario para créditos).
4. Planificar con la demo de domingo 12:00 como fecha límite real, con las noches cerradas a las 23:00.
