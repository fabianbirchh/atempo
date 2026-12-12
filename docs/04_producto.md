# 04 · Producto, ideas y demo

> 🧭 **Revisión del 11/12:** hallazgos, decisiones y propuestas priorizadas en [13_producto_explicabilidad.md](13_producto_explicabilidad.md). Si algo de aquí no coincide, manda el documento 13.

## Para quién

| Persona | Qué necesita | Cuándo lo usa |
|---|---|---|
| **Neurólogo/a** | Saber si este paciente necesita hablar ya de la gastrostomía o la VNI | En la consulta, en ~15 min |
| **Unidad de ELA** | Saber qué pacientes priorizar | Al planificar la agenda |
| **Paciente y familia** | Entender qué viene y decidir con calma, sin miedo | Antes y después de la visita |

---

## Pantallas de la app

| Pantalla | Qué hace |
|---|---|
| **📋 Pacientes** | Lista de los pacientes del neurólogo con su nivel de alerta, ordenada por urgencia de la ventana segura (*"3 pacientes entran en zona roja en los próximos 3 meses"*). Buscador. |
| **🧑‍⚕️ Ficha** | Todo lo de la *Vista 1* (abajo) + historial de visitas + botón **"Explicar para…"** médico / paciente / familia. |
| **➕ Nueva visita** | Formulario: 12 ítems ALSFRS-R (con 5a/5b), FVC %, peso. **Validación** (ítems 0–4; aviso al pasar de 5a a 5b: *"¿ya lleva gastrostomía?"*; alerta si la FVC cae > 10 puntos). Al guardar → **el modelo recalcula al momento** y se ve el cambio. |
| **👤 Nuevo paciente** | Alias (sin nombre real), sexo, año de nacimiento, fecha de inicio y de diagnóstico, inicio bulbar/espinal, riluzol. |
| **🧠 Modelo** | Versión vigente y su historial; métricas clínicas (C-index, calibración, curva de decisión, sensibilidad en el umbral); variables con hazard ratio e IC; botón **"Reentrenar con los datos nuevos"** → candidato vs. vigente → **"Promover"** (aprobación humana). |

## Vista 1 · Consulta (neurólogo)

1. **Cabecera del paciente:** edad, tipo de inicio, meses desde el inicio, ΔFS.
2. **Línea temporal** con la escala ALSFRS-R por dominios, la FVC % y el peso, con los umbrales marcados (FVC 50 %, ítem 3 = 1).
3. **Dos curvas de riesgo** (N y R) para los próximos 12 meses, con banda de incertidumbre.
4. **🪟 La ventana segura:** una barra que muestra cuántos meses quedan antes de que la respiración haga arriesgada la gastrostomía.
5. **Nivel de alerta + mensaje:**
   - 🟢 *Sin señales de alarma. Revaluar en la próxima visita.*
   - 🟡 *Vigilar: la deglución empeora más rápido de lo esperado.*
   - 🔴 *La respiración probablemente fallará antes → valorar adelantar la gastrostomía.*
6. **¿Por qué?** Los 3 factores que más pesan, en frases.
7. **Comparación con pacientes similares:** "de 100 pacientes parecidos, a los 6 meses…" (icon array).

## Vista 2 · Paciente y familia (redactada por el narrador)

El texto lo redacta el **narrador** (Gemini, Ollama local o plantillas) a partir de la salida estructurada del modelo. **El narrador no sabe nada por sí mismo: solo pone en palabras lo que ha calculado el modelo** (ver [08_arquitectura.md §6](08_arquitectura.md)).

Principios: **lenguaje claro, nada de porcentajes alarmantes, orientado a la acción**, sin curvas de supervivencia.

- *"Cómo estás ahora"*: dibujos sencillos de comer, hablar y respirar, con su evolución.
- *"Qué puede venir"*: *"En los próximos meses es probable que comer cueste más. Es un buen momento para hablar de la sonda con tu equipo médico."*
- *"Qué es una gastrostomía"*: explicación breve, por qué hacerla a tiempo y qué permite (seguir comiendo por placer, sin presión).
- **"Prepara tu próxima visita":** preguntas sugeridas para llevar al médico.
- En **catalán y castellano**.

## Vista 3 · Unidad (si da tiempo)

**Lista priorizada** de todos los pacientes de la unidad, ordenada por urgencia de la ventana segura: *"3 pacientes entran en zona roja en los próximos 3 meses"*.

---

## 💡 Ideas creativas (por orden de valor/esfuerzo)

0. **🔄 Modelo adaptativo:** la predicción cambia con cada visita; el modelo se recalibra con el hospital y se reentrena con versiones y control de calidad. Mensaje: *"Atempo aprende de cada hospital que lo usa, sin perder rigor"*.

1. **🪟 "La ventana segura"**: en lugar de dos números sueltos, un concepto único y visual: *¿cuánto margen me queda para hacer la PEG con seguridad?* Es nuestra seña de identidad.
2. **⏪ Máquina del tiempo:** un control deslizante que recorre las visitas pasadas del paciente y muestra cómo habría cambiado la predicción. Demuestra que es dinámica y **que habría avisado a tiempo**.
3. **🔮 Simulador "¿y si…?":** *"Si en la próxima visita el ítem 3 baja a 2 y pierde 2 kg, ¿cómo cambia?"*. Ayuda al médico a entender el modelo.
4. **📄 Resumen de una página** imprimible para la historia clínica.
5. **🎙️ La voz como pista temprana (VOC-ALS):** análisis aparte de si rasgos acústicos (vocales sostenidas, ritmo de "pa-ta-ka") se relacionan con el dominio bulbar. Abre la puerta a **detectar la afectación antes de que caiga la escala**, incluso con una grabación desde el móvil en casa.
6. **🧭 Hoja de ruta de la conversación:** cuándo plantear cada tema (nutrición, ventilación, voluntades anticipadas) según el riesgo estimado.

---

## 🎬 Guion de la demo (3–4 minutos)

1. **Gancho (20 s):** *"Cada comida puede ser un esfuerzo. Si la gastrostomía llega tarde, la operación se vuelve peligrosa. Si llega pronto, ocupa el hueco de otro paciente. ¿Cuándo es el momento?"*
2. **Paciente real (sintético) (60 s):** se abre la vista de consulta y se recorre con la máquina del tiempo. En la visita 4 el nivel de alerta pasa a 🔴: *"La respiración fallará antes. La ventana segura se cierra en ~4 meses."* Se muestran los factores.
3. **Nueva visita en directo (30 s):** se añade una visita (baja el ítem 3, pierde 2 kg) → el pronóstico se recalcula al momento.
4. **"Explicar para…" (30 s):** el mismo pronóstico redactado para el médico y para la familia, en catalán. *"El narrador no sabe medicina: solo explica lo que ha calculado el modelo."*
5. **Modelo adaptativo + rigor (40 s):** pantalla 🧠 Modelo: métricas clínicas (no *accuracy*), calibración, curva de decisión; botón "Reentrenar" → v2 vs. v1 → promover.
6. **Honestidad y futuro (20 s):** limitaciones (población de ensayo), siguiente paso (validar con datos de Bellvitge), extra de la voz.

> En la DemoFair **se valora la demo, no el pitch**: que todo funcione en vivo con datos sintéticos (los reales no se pueden enseñar en público).
