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

## 2. Eje temporal
- PRO-ACT da los tiempos como **días relativos** (*delta*) al inicio del ensayo.
- Lo pasamos a **días desde el inicio de síntomas** (con el *Onset_Delta* de la historia de ELA) y también **días desde la visita actual** (para el *landmarking*).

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

## 4. Modelos (de menos a más)

### 4.0 Línea base "a ojo de clínico"
Solo **ΔFS + tipo de inicio**. Es nuestra vara de medir: si no la superamos, no aportamos.

### 4.1 Reproducir la literatura
Un modelo **estático** desde la primera visita, al estilo de los publicados (Lizio et al., 2026). Así cumplimos con "reproducir un modelo publicado e intentar mejorarlo".

### 4.2 Modelo principal: predicción dinámica con *landmarking* y riesgos competitivos
1. Cada visita *t* de cada paciente es un **punto de referencia** (*landmark*).
2. Desde ahí, el tiempo hasta N, R o D, truncado a 12 meses.
3. **Cox por causa** (*cause-specific Cox*), uno para N y otro para R, tratando el otro evento y la muerte como censura. Con ellos se calcula la **incidencia acumulada** de cada evento.
   - **Con penalización LASSO** (`CoxPHFitter(penalizer=…, l1_ratio=1.0)`): se queda solo con las variables que aportan → modelo pequeño (8–10 variables) que cabe en una pantalla. El `penalizer` se elige por validación cruzada por paciente.
   - Interpretable: **hazard ratio con intervalo de confianza** por variable; se puede explicar a un neurólogo.
   - Librerías: `lifelines`, `scikit-survival`.
4. `P(R antes que N)` se obtiene combinando las dos curvas.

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
| Validación externa | **Dejar fuera ensayos enteros** (*leave-one-trial-out*): ¿funciona con pacientes de otro estudio? |
| Discriminación | C-index; **AUC dependiente del tiempo** a 3, 6 y 12 meses |
| **Calibración** | Gráfico de calibración, pendiente de calibración y Brier: si dice 40 %, ¿pasa ~40 % de las veces? |
| Utilidad clínica | **Curva de decisión** (*decision curve analysis*): ¿mejor que "operar a todos" o "a nadie"? |
| Umbral del semáforo | **Sensibilidad** (prioritaria), especificidad, VPP y VPN en el umbral elegido |

> **Por qué no *accuracy*:** es un pronóstico en el tiempo con censura, no una clasificación. La mayoría de visitas no tienen evento en 6 meses: un modelo que siempre dijera "no" sacaría buena *accuracy* y no serviría para nada. Y no es un **diagnóstico** (¿tiene la enfermedad?) sino un **pronóstico** (¿cuándo necesitará X?).
| Equidad | Rendimiento por sexo, edad y tipo de inicio |
| Comparativa | Línea base vs. modelo estático vs. modelo dinámico |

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
