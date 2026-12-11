# 03 · Datos

## Fuentes

| Fuente | Qué tiene | Acceso | Uso en PEGasus |
|---|---|---|---|
| **[PRO-ACT](https://ncri1.partners.org/ProACT)** | 13.717 pacientes de 44 ensayos; ALSFRS(R) en ~9.750, FVC en ~9.430, constantes vitales, demografía, historia de ELA, fallecimientos, analíticas | ✅ **Recibido** (11/12) por DM de djg: `2026_07_28_PROACT_ALL_FORMS.zip`. Vía: registro en PRO-ACT + pedir copia a Alejandro o djg | **Principal:** eventos, entrenamiento y validación |
| **[VOC-ALS](https://www.synapse.org/Synapse:syn53009474/files/)** | 153 personas (102 con ELA, 51 controles): vocales A/E/I/O/U y sílabas KA/PA/TA + `VOC-ALS.xlsx` con datos clínicos y acústicos | ✅ **Recibido** `VOC-ALS.xlsx` por DM de djg (los audios, vía Synapse) | **Extra:** ¿detecta la voz la afectación bulbar? (una sola visita por persona → no sirve para predecir *cuándo*) |
| **Datos sintéticos** | Mismo formato que PRO-ACT, generados por nosotros | Libre | Desarrollo, pruebas y **demo pública** |

Otras fuentes revisadas y descartadas para este fin de semana:
- [Longitudinal ALS Cohort (Padua, Zenodo)](https://zenodo.org/records/17671190): sería ideal (ALSFRS-R, gastrostomía, espirometría), pero los datos requieren solicitud formal. El **diccionario de datos** sí es público y sirve de referencia.
- [Answer ALS](https://data.answerals.org): requiere cuenta y acuerdo de uso.

## Lo que PRO-ACT tiene y no tiene (presentación del IDIBELL)

- **Sí:** ALSFRS y ALSFRS-R, peso, capacidad vital, analíticas, tratamientos, supervivencia.
- **No:** fechas de gastrostomía ni de VNI, fechas de calendario (todo es relativo al inicio del ensayo), centro ni país.
- **Criterios de entrada típicos:** 18–75 años, < 36 meses de enfermedad, capacidad vital ≥ 70 %, ítems 3 y 12 ≥ 3. Casi nadie entra con sonda o VNI, y la población es más leve que la de la consulta (supervivencia mediana 3,9 años frente a 2,6 en el registro poblacional).

## ⚠️ Restricciones de PRO-ACT (obligatorias)

Del acuerdo que se acepta al registrarse:
1. **Prohibido usar herramientas públicas de IA** (chatbots, asistentes de código…) para *procesar, analizar o interactuar con* los datos.
2. **Prohibido compartir el acceso** con nadie.
3. **Prohibido divulgar los datos.**

**Cómo trabajamos:**
- Los datos reales viven solo en `data/raw/` del portátil de quien tiene acceso, y **`.gitignore` impide subirlos**.
- Todo el código se desarrolla y prueba con **datos sintéticos** y se ejecuta sobre los reales en local.
- Para pedir ayuda: solo mensajes de error, **nunca filas de datos**.
- La copia que nos ha pasado el IDIBELL es de PRO-ACT: **aplicamos las mismas condiciones**.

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
| Fechas relativas (*delta*) | Convertir a días desde el inicio de síntomas; entrada retardada si se usa ese eje |
| No hay fechas de PEG ni VNI | Deducirlas de la escala (ítem 3, 5a/5b, ítem 12) |
| Abandonos no aleatorios (se va quien empeora) | Decirlo como limitación; mirar si el abandono se asocia a caída rápida |
| Escala antigua vs. revisada | Usar solo pacientes con ALSFRS-R para R por ítem 12; FVC como alternativa |
| Seguimiento corto (~12–18 meses) → mucha censura | Modelos de supervivencia (no clasificación ingenua) |
| Visitas irregulares | Variables con "tiempo desde la última visita"; pendientes robustas |
| Valores que faltan | Arrastrar el último valor conocido (sin mirar al futuro) + indicador de "falta" |
| Población de ensayo ≠ consulta real | Decirlo como limitación; proponer validación con datos de Bellvitge |
