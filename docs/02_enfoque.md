# 02 · Cómo lo resolvemos

## La pregunta que respondemos

No vamos a por todo, sino a por **una pregunta bien resuelta**:

> **"Desde la visita de hoy, ¿qué probabilidad hay de necesitar soporte nutricional y ventilación en los próximos meses, y cuál llegará antes?"**

**Salida por visita:**
- `P(N ≤ h)` y `P(R ≤ h)` para h = 3, 6 y 12 meses (incidencia acumulada).
- `P(R antes que N)` → **ventana segura**: margen estimado antes de que la respiración haga arriesgada la gastrostomía.
- **Factores** que más pesan en ese paciente.
- **Mensaje** de apoyo: *"Valorar adelantar la gastrostomía"*, *"Vigilar en la próxima visita"*, *"Sin señales de alarma"*.

---

## 1. Definición de eventos (a validar con el IDIBELL)

| Evento | Definición principal | Alternativa / sensibilidad |
|---|---|---|
| **N, nutricional** | Primera visita con **ítem 3 ≤ 1** o con **ítem 5b** puntuado (ya lleva gastrostomía) | Pérdida de peso ≥ 10 % respecto al basal |
| **R, respiratorio** | Primera visita con **ítem 12 ≤ 3** (ya usa VNI) | **FVC < 50 %** del teórico; ortopnea (ítem 11 ≤ 2?) |
| **D, fallecimiento** | Fecha de muerte | Evento **competidor** |
| Censura | Última visita sin evento | — |

**Decisiones clave:**
- **Fecha del evento** = fecha de la primera visita en que se cumple. Como el evento real ocurrió *entre* la visita anterior y esa, se puede usar el punto medio como análisis de sensibilidad (**censura por intervalo**).
- La **escala antigua** (ALSFRS, sin ítems 10–12 separados) no permite definir R por el ítem 12 → usar FVC o excluir para R.
- Pacientes que **ya tienen el evento en la primera visita** no sirven para predecir ese evento.
- **Análisis de sensibilidad:** repetir con las definiciones alternativas y comprobar que las conclusiones se mantienen. Esto suma puntos ante médicos.
- ✅ **Confirmado por el IDIBELL** (diapositiva del reto): gastrostomía = ítem 3 ≤ 1, el paso de 5a a 5b lo confirma; VNI = ítem 12 ≤ 3.
- ⚠️ **La etiqueta es una decisión, no un hecho biológico** (mentor): estos ítems dicen que el paciente *lleva* sonda o *usa* BiPAP, no que lo *necesite*; hay quien no la quiere. Nuestro modelo principal predice **el procedimiento**; como análisis secundario predecimos **la necesidad** (pérdida de peso ≥ 10 %, FVC < 50 %). Lo decimos explícitamente en la demo.

## 2. Eje temporal
- PRO-ACT da los tiempos como **días relativos** (*delta*) al inicio del ensayo. No hay fechas de calendario.
- Lo pasamos a **días desde el inicio de síntomas** (con el *Onset_Delta* de la historia de ELA) y también **días desde la visita actual** (para el *landmarking*).
- **Tiempo cero** (primera de las 6 preguntas del mentor): en el modelo dinámico, **la visita en la que el clínico tiene los datos** (el *landmark*). Así no mezclamos inicio de síntomas, diagnóstico y entrada al ensayo.
- **Truncamiento por la izquierda:** los pacientes entran al ensayo meses después del inicio y solo si siguen bien. Si algún modelo usa "tiempo desde el inicio de síntomas" como eje, hay que usar **entrada retardada** (`entry_col` en `lifelines`).

## 3. Variables por visita (solo información pasada)

| Grupo | Variables |
|---|---|
| Escala | Total ALSFRS-R; subtotales bulbar (1–3), motor fino (4–6), motor grueso (7–9), respiratorio (10–12); ítems 1, 2, 3, 10, 11 y 12 sueltos |
| **Velocidad** | **ΔFS** = (48 − total) / meses desde el inicio; pendiente del total y del dominio bulbar y respiratorio en las últimas visitas; aceleración |
| Respiración | FVC % del teórico, su pendiente, la mínima hasta ahora |
| Nutrición | % de peso perdido desde la primera visita, ritmo de pérdida (kg/mes), IMC |
| Paciente | Edad, sexo, **inicio bulbar o espinal**, meses desde el inicio, retraso diagnóstico, riluzol |
| Historia | Número de visitas, tiempo desde la última |

> ⚠️ **Sin mirar al futuro:** cada fila solo puede contener datos con fecha ≤ la visita.

> ⚠️ **Sin la respuesta entre los predictores** (mentor): el modelo de **N no usa el ítem 5 (5a/5b)** y el de **R no usa el ítem 12**, porque definen el evento. El ítem 3 en visitas anteriores al evento sí es legítimo (forma parte de la subescala bulbar que usa Lizio), pero lo confirmamos con el IDIBELL.

> **Subescalas antes que el total** (mentor): dos pacientes con 36 puntos pueden tener perfiles opuestos. Prioridad a la **bulbar** para N y a la **respiratoria** (10–11) para R. Candidatas extra: estadio **King's** y **MiToS**, que los neurólogos conocen.

## 4. Modelos (de menos a más)

### 4.0 Línea base "a ojo de clínico"
Solo **ΔFS + tipo de inicio**. Es nuestra vara de medir: si no la superamos, no aportamos.

### 4.1 Reproducir la literatura: AF-PM de Lizio et al. 2026
El artículo publica la ecuación, así que la aplicamos **tal cual** (sin reentrenar) a cada visita de PRO-ACT: es una **validación externa** del modelo publicado.

```
logit P(gastrostomía en 6 meses) = 3,324 + 0,073 · edad − 0,694 · subescala bulbar − 0,032 · FVC %
```

En su cohorte: índice C 0,91, Brier 0,123, corte 0,578 (sensibilidad 83 %, especificidad 87 %). También la reajustamos con nuestros datos (mismas 3 variables) para separar "las variables no sirven" de "los coeficientes no se trasladan". Detalles en [09_novedades_slack.md §5](09_novedades_slack.md).

### 4.2 Modelo principal: predicción dinámica con *landmarking* y riesgos competitivos
1. Cada visita *t* de cada paciente es un **punto de referencia** (*landmark*).
2. Desde ahí, el tiempo hasta N, R o D, truncado a 12 meses.
3. **Cox por causa** (*cause-specific Cox*), uno para N y otro para R, tratando el otro evento y la muerte como censura. Con ellos se calcula la **incidencia acumulada** de cada evento.
   - **Con penalización LASSO** (`CoxPHFitter(penalizer=…, l1_ratio=1.0)`): se queda solo con las variables que aportan → modelo pequeño (8–10 variables) que cabe en una pantalla. El `penalizer` se elige por validación cruzada por paciente.
   - Interpretable: **hazard ratio con intervalo de confianza** por variable; se puede explicar a un neurólogo.
   - Librerías: `lifelines`, `scikit-survival`.
4. `P(R antes que N)` se obtiene combinando las dos curvas.
5. **Comprobación no paramétrica:** incidencia acumulada con **Aalen–Johansen** (`lifelines.AalenJohansenFitter`) por grupos (p. ej. inicio bulbar vs. espinal). **Nunca 1 − Kaplan–Meier** tratando la muerte como censura: sobreestima el riesgo (lo remarcó el mentor).
6. Alternativa a valorar: **Fine–Gray** (modela directamente la incidencia acumulada).

### 4.3 Mejora si da tiempo
- **Tiempo discreto con gradient boosting** (LightGBM): para cada visita y horizonte, clasificar en {N primero, R primero, D primero, nada} → probabilidades directas; con **SHAP** para la explicación.
- **Random Survival Forest** (`scikit-survival`).
- **Modelos mixtos** para suavizar la trayectoria de la escala y la FVC antes de extraer pendientes.

### 4.4 Idea extra: proyección de trayectorias
Ajustar una curva por paciente (lineal o por tramos) a la FVC y al ítem 3, y **proyectar cuándo cruzan los umbrales** (FVC 50 %, ítem 3 = 1). Muy visual, fácil de explicar, y sirve de segunda opinión frente al modelo.

## 5. Evaluación

| Qué | Cómo |
|---|---|
| Partición | **Por paciente** (nunca por visita) |
| Validación interna-externa | **Dejar fuera ensayos enteros** (*leave-one-trial-out*) y por **subgrupos**: ¿funciona con pacientes de otro estudio? PRO-ACT no tiene fechas, así que no cabe validación temporal |
| Discriminación | C-index; **AUC dependiente del tiempo** a 3, 6 y 12 meses |
| **Calibración** | Gráfico de calibración **en cada horizonte** (3, 6, 12 meses), pendiente de calibración y Brier: si dice 30 %, ¿pasa ~30 % de las veces? |
| Utilidad clínica | **Curva de decisión** (*decision curve analysis*): ¿mejor que "operar a todos" o "a nadie"? |
| Umbral del nivel de alerta | **Sensibilidad** (prioritaria), especificidad, VPP y VPN en el umbral elegido |

> **Por qué no *accuracy*:** es un pronóstico en el tiempo con censura, no una clasificación. La mayoría de visitas no tienen evento en 6 meses: un modelo que siempre dijera "no" sacaría buena *accuracy* y no serviría para nada. Y no es un **diagnóstico** (¿tiene la enfermedad?) sino un **pronóstico** (¿cuándo necesitará X?).
| Equidad | Rendimiento por sexo, edad y tipo de inicio |
| Comparativa | Línea base ΔFS vs. **Lizio AF-PM** (publicado) vs. modelo dinámico |
| Cómo lo contamos | Siguiendo la guía **TRIPOD+AI** y respondiendo a las **6 preguntas del mentor** ([09 §4](09_novedades_slack.md)) |

## 6. Explicabilidad
- Global: **hazard ratios con intervalo de confianza** de las variables que sobreviven a LASSO. "Significativo" no basta (con miles de pacientes casi todo lo es): importa el **tamaño del efecto**.
- Por paciente: los 3 factores que más empujan el riesgo, en lenguaje claro ("caída rápida del ítem de deglución", "8 % de peso perdido en 3 meses").
- Global: importancia de variables + curvas de efecto (p. ej. cómo cambia el riesgo según la pendiente de la FVC).

## 7. Modelo adaptativo y narrador

- **Adaptativo** en tres niveles (paciente en cada visita · recalibración con el hospital · reentreno con versiones y puerta de calidad): ver [08_arquitectura.md §3](08_arquitectura.md).
- **Narrador LLM** que solo redacta la salida del modelo para médico, paciente o familia: ver [08_arquitectura.md §6](08_arquitectura.md).

## 8. Pila tecnológica
- Python, `pandas`, `numpy`
- `lifelines`, `scikit-survival`, `scikit-learn`, `lightgbm`, `shap`
- `plotly` para gráficos interactivos
- `streamlit` para la interfaz + **SQLite** para pacientes y visitas
- `google-genai` (Gemini) u **Ollama** (local) para el narrador; plantillas como plan B
- Todo **en local**: los datos no salen del portátil (al LLM externo solo le llega la salida del modelo, sin datos identificativos).
