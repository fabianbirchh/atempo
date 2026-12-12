# 08 · Arquitectura: la estación de trabajo del neurólogo

Atempo no es "un modelo con gráficos": es **la herramienta que el neurólogo tendría en la consulta**. Ahí están sus pacientes, añade visitas nuevas, el modelo da el pronóstico al momento y lo explica a quien haga falta: médico, paciente o familia.

```
┌──────────────────────────── App Atempo (Streamlit, local) ────────────────────────────┐
│                                                                                        │
│  📋 Pacientes      🧑‍⚕️ Ficha            ➕ Nueva visita     👤 Nuevo paciente   🧠 Modelo │
│  lista ordenada   evolución +          ALSFRS-R 12 ítems  datos basales     métricas,  │
│  por urgencia     pronóstico +         + FVC + peso       + inicio          versiones, │
│                   ventana segura +     (con validación)                     reentrenar │
│                   explicación                                                          │
└──────┬───────────────────┬──────────────────────┬──────────────────────────┬───────────┘
       │                   │                      │                          │
       ▼                   ▼                      ▼                          ▼
 ┌───────────┐      ┌─────────────┐       ┌──────────────┐          ┌────────────────┐
 │  SQLite   │      │  predict    │       │  explain     │          │ registry +     │
 │ pacientes │─────►│ (modelo     │──────►│ (salida      │────┐     │ retrain        │
 │ visitas   │      │  vigente)   │       │ estructurada)│    │     │ (versiones del │
 │ predicc.  │      └──────▲──────┘       └──────────────┘    │     │  modelo)       │
 └───────────┘             │                                  ▼     └───────┬────────┘
                           │                         ┌─────────────────┐    │
                           └─────────────────────────┤ narrator (LLM)  │    │
                              modelo vigente         │ Gemini · Ollama │    │
                              ◄──────────────────────┤ · plantillas    │    │
                                                     └─────────────────┘    │
                           ◄────────────────────────────────────────────────┘
```

## 1. Componentes

| Módulo | Responsabilidad |
|---|---|
| `db.py` | Base de datos **SQLite** local: pacientes, visitas, predicciones guardadas. Se precarga con pacientes sintéticos para la demo. |
| `load.py`, `events.py`, `features.py` | Preparación de datos y variables por visita (las mismas funciones sirven para entrenar y para predecir). |
| `models.py` | Línea base + **Cox por causa con penalización LASSO** (pocas variables, explicable). |
| `evaluate.py` | Métricas clínicas: discriminación, calibración, utilidad clínica, umbral. |
| `registry.py` | **Versiones del modelo**: guardar, listar, cargar el vigente, promover uno nuevo. |
| `retrain.py` | **Ciclo adaptativo**: recalibrar o reentrenar con datos nuevos y decidir si se promueve. |
| `predict.py` | Pronóstico para un paciente a partir de su historia en la BD. |
| `explain.py` | Convierte el pronóstico en una **salida estructurada** (JSON) y en textos con **plantillas**. |
| `narrator.py` | Capa LLM: **redacta** la salida estructurada para médico, paciente o familia. Proveedores: Gemini (API), Ollama (local) o plantillas. |
| `viz.py` | Gráficos plotly. |
| `app/app.py` | Interfaz. |

## 2. Base de datos (SQLite)

```sql
patients(patient_id PK, alias, sex, birth_year, onset_date, diagnosis_date,
         onset_site, riluzole, created_at)
visits(visit_id PK, patient_id FK, visit_date,
       q1..q4, q5a, q5b, q6..q9, r1_dyspnea, r2_orthopnea, r3_resp_insufficiency,
       fvc_pct, weight_kg, height_cm, notes, created_at)
predictions(pred_id PK, visit_id FK, model_version,
            p_n_3m, p_n_6m, p_n_12m, p_r_3m, p_r_6m, p_r_12m,
            p_r_before_n, safe_window_months, traffic_light, top_factors_json, created_at)
outcomes(outcome_id PK, patient_id FK, event_type ∈ {PEG, NIV, death}, event_date, source)
```

- `alias` en lugar de nombre: **la demo no guarda datos identificativos**.
- `outcomes` registra lo que **de verdad pasó** (se puso la PEG, empezó la VNI). Es lo que alimenta el reentreno.
- Cada predicción guarda con **qué versión del modelo** se hizo (trazabilidad).

## 3. Modelo adaptativo 🔄

"Adaptativo" en tres niveles, de más simple a más potente:

| Nivel | Qué se adapta | Cuándo | Cómo |
|---|---|---|---|
| **1 · Paciente** | La predicción de cada paciente | **En cada visita nueva** | El modelo usa toda la historia acumulada (*landmarking*) |
| **2 · Hospital** | La **calibración** a la población local | Cuando hay ≥ N resultados locales | Recalibración: ajustar la escala de riesgo a lo observado en el hospital. Barato y robusto. Corrige que PRO-ACT (ensayos) ≠ consulta real |
| **3 · Modelo** | Los **coeficientes** | Periódicamente (p. ej. cada trimestre) o a demanda | Reentreno con PRO-ACT + resultados locales → nueva versión |

### Ciclo de reentreno con control de calidad

```
 datos nuevos (visitas + outcomes)
          │
          ▼
   entrenar candidato vN+1 ──► evaluar en datos que no ha visto
          │                         │
          │        ¿C-index ≥ vigente − margen  Y  calibración no peor?
          │                 │ sí                      │ no
          ▼                 ▼                         ▼
   registry: guardar   promover a "vigente"     se queda como "candidato"
   métricas + fecha    (el médico lo aprueba)   (se muestra el motivo)
```

**Reglas:**
- **Nunca se reentrena con cada visita a ciegas:** el modelo necesita **resultados** (si al final necesitó PEG o VNI), que llegan meses después.
- **Una versión nueva solo sustituye a la vigente si no empeora**, y la aprobación es **humana** (pantalla 🧠 Modelo).
- Se guarda el **historial de versiones** con sus métricas y se puede **volver atrás**.
- Vigilancia de **deriva**: si los pacientes nuevos se parecen poco a los de entrenamiento (edad, velocidad de progresión…), se avisa.
- En un uso real, cada cambio de modelo requeriría gobernanza (validación clínica y marco regulatorio de software sanitario). Lo decimos en la presentación.

**Demo:** en la pantalla 🧠 Modelo, botón *"Reentrenar con los datos nuevos"* → se ve el candidato v2 frente a v1 (C-index, calibración, curva de decisión) y el botón *"Promover"*.

## 4. Métricas: por qué no *accuracy*

Es un **pronóstico en el tiempo con censura**, no una clasificación. *Accuracy* engaña: la mayoría de visitas no tienen evento en 6 meses y un modelo que siempre dice "no" sacaría buena nota.

| Qué | Métrica | Pregunta |
|---|---|---|
| Discriminación | **C-index**, **AUC dependiente del tiempo** a 3/6/12 m | ¿Pone por delante a quien antes lo necesitará? |
| **Calibración** | Gráfico de calibración, pendiente de calibración, **Brier** | Si dice 40 %, ¿pasa ~40 %? (lo más importante para un médico) |
| **Utilidad clínica** | **Curva de decisión** (beneficio neto) | ¿Usarlo es mejor que "PEG a todos" o "a nadie"? |
| En el umbral del nivel de alerta | **Sensibilidad**, especificidad, VPP, VPN | Priorizamos **sensibilidad**: no detectar a quien necesitaba adelantar la PEG es peor que adelantar una conversación |

## 5. Modelo explicable

- **Cox por causa con LASSO** (`lifelines.CoxPHFitter(penalizer=…, l1_ratio=1.0)`): selecciona solo las variables que aportan → modelo de 8–10 variables que cabe en una pantalla.
- Por variable: **hazard ratio + intervalo de confianza**. Ej.: *"cada punto que cae el ítem de deglución multiplica el riesgo de necesitar sonda ×1,4 (IC 95 %: 1,3–1,5)"*.
- Por paciente: contribución de cada variable = coeficiente × (valor − media) → **los 3 factores que más empujan** su riesgo.
- ⚠ "Significativo" no basta: con miles de pacientes casi todo sale significativo. Importa el **tamaño del efecto** y que la variable sobreviva a LASSO.

## 6. El narrador LLM: "el modelo no sabe nada, solo explica"

**Principio:** el LLM **no calcula, no predice y no decide**. Recibe la **salida estructurada** del modelo y la **redacta** para quien la lee.

```json
{
  "audience": "familia",
  "language": "es",
  "patient": {"alias": "P-014", "age": 61, "onset": "bulbar", "months_since_onset": 18},
  "prediction": {"p_n_6m": 0.35, "p_r_6m": 0.55, "p_r_before_n": 0.68,
                 "safe_window_months": 4, "traffic_light": "red"},
  "top_factors": [["Caída rápida de la deglución (ítem 3)", "+"],
                  ["Pérdida de peso del 8 % en 3 meses", "+"],
                  ["FVC 58 %, bajando 3 puntos/mes", "+"]],
  "model": {"version": "v2", "c_index": 0.78}
}
```

**Tres audiencias:**
- **Médico:** técnico; riesgos, hazard ratios, incertidumbre, versión del modelo.
- **Paciente:** lenguaje claro, sin porcentajes que asusten, orientado a la acción (*"es un buen momento para hablar de…"*).
- **Familia / cuidador:** qué preparar, qué preguntar en la próxima visita.

**Proveedores** (variable `LLM_PROVIDER` en `.env`):
| Proveedor | Pros | Contras |
|---|---|---|
| `gemini` (API de Google) | Buena calidad, rápido, fácil | Los datos salen del ordenador → **solo salida estructurada sin datos identificativos** |
| `ollama` (local, p. ej. Llama 3.2 3B / Qwen 2.5 3B) | **Nada sale del ordenador** | Algo menos de calidad; hay que instalarlo |
| `templates` (por defecto) | Siempre funciona, sin coste, determinista | Menos natural |

**Barreras de seguridad:**
1. *Prompt* cerrado: "Explica SOLO con los datos del JSON. No añadas diagnósticos, tratamientos ni cifras que no estén. Recuerda que decide el equipo médico."
2. **Comprobación automática:** los números del texto deben coincidir con los del JSON; si no, se usa la plantilla.
3. **Minimización:** al LLM no le llegan nombre, historia clínica ni fechas exactas; nunca datos de PRO-ACT.
4. **Plan B:** sin clave, sin internet o con error → plantillas.

## 7. Seguridad y privacidad

- Todo corre **en local**; la BD SQLite es un archivo en el portátil y **no se sube** (`.gitignore`).
- Claves de API en `.env` (no se sube); plantilla en `.env.example`.
- Modelos entrenados con datos reales: **solo en local** (`models/` está en `.gitignore`). En la demo pública, modelo entrenado con datos sintéticos.
