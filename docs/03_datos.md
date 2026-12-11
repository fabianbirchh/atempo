# 03 · Datos

## Fuentes

| Fuente | Qué tiene | Acceso | Uso en PEGasus |
|---|---|---|---|
| **[PRO-ACT](https://ncri1.partners.org/ProACT)** | 13.717 pacientes de 44 ensayos; ALSFRS(R) en ~9.750, FVC en ~9.430, constantes vitales, demografía, historia de ELA, fallecimientos, analíticas | Registro individual (en revisión) **o** a través del IDIBELL | **Principal:** eventos, entrenamiento y validación |
| **[VOC-ALS](https://www.synapse.org/Synapse:syn53009474/files/)** | 153 personas (102 con ELA, 51 controles): vocales A/E/I/O/U y sílabas KA/PA/TA + `VOC-ALS.xlsx` con datos clínicos y acústicos | Cuenta de Synapse | **Extra:** ¿detecta la voz la afectación bulbar? (una sola visita por persona → no sirve para predecir *cuándo*) |
| **Datos sintéticos** | Mismo formato que PRO-ACT, generados por nosotros | Libre | Desarrollo, pruebas y **demo pública** |

Otras fuentes revisadas y descartadas para este fin de semana:
- [Longitudinal ALS Cohort (Padua, Zenodo)](https://zenodo.org/records/17671190): sería ideal (ALSFRS-R, gastrostomía, espirometría), pero los datos requieren solicitud formal. El **diccionario de datos** sí es público y sirve de referencia.
- [Answer ALS](https://data.answerals.org): requiere cuenta y acuerdo de uso.

## ⚠️ Restricciones de PRO-ACT (obligatorias)

Del acuerdo que se acepta al registrarse:
1. **Prohibido usar herramientas públicas de IA** (chatbots, asistentes de código…) para *procesar, analizar o interactuar con* los datos.
2. **Prohibido compartir el acceso** con nadie.
3. **Prohibido divulgar los datos.**

**Cómo trabajamos:**
- Los datos reales viven solo en `data/raw/` del portátil de quien tiene acceso, y **`.gitignore` impide subirlos**.
- Todo el código se desarrolla y prueba con **datos sintéticos** y se ejecuta sobre los reales en local.
- Para pedir ayuda: solo mensajes de error, **nunca filas de datos**.
- Preguntar al IDIBELL si la copia que nos dan tiene las mismas condiciones.

## Tablas de PRO-ACT que usaremos

> Nombres de columnas orientativos: **verificar con el diccionario de datos** cuando tengamos acceso.

| Tabla | Columnas clave | Para qué |
|---|---|---|
| ALSFRS(R) | `subject_id`, `ALSFRS_Delta`, `Q1`…`Q10`, `Q5a`/`Q5b`, `R1_Dyspnea`, `R2_Orthopnea`, `R3_Respiratory_Insufficiency`, totales | Eventos N y R; trayectoria |
| Forced Vital Capacity | `subject_id`, `FVC_Delta`, % del teórico (varios intentos → nos quedamos con el máximo) | Evento R alternativo; variables respiratorias |
| Vital Signs | `subject_id`, `Vital_Signs_Delta`, peso, talla | Pérdida de peso, IMC |
| Demographics | `subject_id`, edad, sexo | Variables basales |
| ALS History | `subject_id`, `Onset_Delta`, `Site_of_Onset`, `Diagnosis_Delta` | Eje temporal, tipo de inicio, retraso diagnóstico |
| Death Data | `subject_id`, `Subject_Died`, `Death_Days` | Evento competidor |
| Riluzole | `subject_id`, uso | Variable de ajuste |

## Problemas esperados y cómo los tratamos

| Problema | Solución |
|---|---|
| Fechas relativas (*delta*) | Convertir a días desde el inicio de síntomas |
| Escala antigua vs. revisada | Usar solo pacientes con ALSFRS-R para R por ítem 12; FVC como alternativa |
| Seguimiento corto (~12–18 meses) → mucha censura | Modelos de supervivencia (no clasificación ingenua) |
| Visitas irregulares | Variables con "tiempo desde la última visita"; pendientes robustas |
| Valores que faltan | Arrastrar el último valor conocido (sin mirar al futuro) + indicador de "falta" |
| Población de ensayo ≠ consulta real | Decirlo como limitación; proponer validación con datos de Bellvitge |
