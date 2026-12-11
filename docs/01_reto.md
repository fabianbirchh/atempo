# 01 · El reto desglosado

**Título:** *Menjar i respirar amb seguretat: quan és el moment de la gastrostomia en l'ELA?*
**Propone:** IDIBELL, Hospital Universitari de Bellvitge (presentado por Alejandro Caravaca, neurólogo e investigador).
**Premio:** 100 € al mejor proyecto del reto (equipos de 1 a 4 personas).

---

## 1. Contexto clínico

- La **ELA** (esclerosis lateral amiotrófica) destruye las neuronas que controlan los músculos. Con el tiempo cuesta moverse, hablar, **tragar** y **respirar**.
- Es **muy heterogénea**: hay pacientes con complicaciones a los pocos meses del diagnóstico y otros que tardan años.
- **Disfagia** (dificultad para tragar) → pérdida de peso, desnutrición y riesgo de que la comida vaya a la vía respiratoria (aspiración).
- **Gastrostomía (PEG):** un tubo pequeño que va al estómago. Mantiene nutrición e hidratación y permite comer con tranquilidad.
- **Ventilación no invasiva (VNI):** una mascarilla, al principio sobre todo de noche, que suple la función respiratoria.

### El dilema
| Si se hace **tarde** | Si se hace **pronto** |
|---|---|
| El paciente llega desnutrido | Quizá aún no la necesitaba |
| La respiración está débil → la intervención es **arriesgada** | Ocupa el hueco de otro paciente que sí la necesitaba |

Las guías recomiendan hacer la gastrostomía **antes** de que la función respiratoria se deteriore, e iniciar la VNI con criterios establecidos (caída de la capacidad pulmonar, dificultad para respirar tumbado…).

### El hueco que señalaron
Ya hay modelos que predicen quién necesitará gastrostomía (Lizio et al., 2026), pero:
1. se han desarrollado con **pocos pacientes**;
2. hacen **una sola predicción** en un momento concreto;
3. **no tienen en cuenta a la vez** cómo evolucionarán la nutrición y la respiración.

> Una herramienta que se actualizara en cada visita y avisara con meses de antelación permitiría hablarlo con calma con el paciente y la familia, programar la gastrostomía y la VNI en el mejor momento y **evitar procedimientos de urgencia**.

## 2. Lo que piden (literal, de la web y de la presentación)

1. **Predecir cuándo** una persona empezará a tener **problemas nutricionales** importantes.
2. **Predecir cuándo** la función respiratoria alcanzará los **criterios de VNI**, y **si eso pasará antes** que lo nutricional (en ese caso convendría adelantar la gastrostomía).
3. **Actualizar las predicciones en cada visita**, aprovechando toda la información acumulada.
4. **Presentarlo de forma comprensible** para el neurólogo, **el paciente y la familia**: app, panel, visualización…

Condiciones:
- Cualquier enfoque: estadística, aprendizaje automático, IA…
- Buen punto de partida: **reproducir un modelo publicado e intentar mejorarlo**.
- **Las soluciones parciales son bienvenidas**: visualizar bien cómo evoluciona la enfermedad ya sería un gran paso.
- Cualquier dataset, indicando su origen.

## 3. La escala clave: ALSFRS-R

12 preguntas puntuadas de 0 a 4 (4 = normal), total de 48, en 4 dominios. Se rellena en cada visita, en ensayos y en clínica.

| Dominio | Ítems |
|---|---|
| Bulbar | 1 habla · 2 salivación · **3 deglución** |
| Motor fino | 4 escritura · **5 cortar comida (5a sin / 5b con gastrostomía)** · 6 vestirse |
| Motor grueso | 7 girarse en la cama · 8 caminar · 9 subir escaleras |
| Respiratorio | **10 disnea** · **11 ortopnea** · **12 insuficiencia respiratoria** |

Lo que nos dijeron en la presentación:
- **Ítem 3 ≤ 1** → el paciente ya necesita sonda para alimentarse.
- **Ítem 5:** se puntúa la versión **A o B** según si lleva gastrostomía o no.
- **Ítem 12 ≤ 3** → el paciente ya lleva VNI.
- **Ítems 10 y 11:** dan idea de los síntomas que pueden indicar la ventilación.

## 4. Datos propuestos
- **PRO-ACT:** la base abierta más grande de ensayos clínicos de ELA. No incluye las fechas de gastrostomía ni de VNI, pero **se deducen de la escala** (el IDIBELL ofrece ayuda para hacerlo). Registro individual gratuito.
- **VOC-ALS:** grabaciones de voz de personas con ELA (Synapse), útiles para explorar la voz como señal de afectación de la deglución.
- Cualquier otra fuente abierta, citando el origen.
- Si no estás registrado en PRO-ACT, **el IDIBELL proporciona los datos** (dicho en la presentación).

## 5. Cómo nos evalúan (bases de la hackathon)

Tres criterios con el mismo peso: **Tecnología**, **Idea e innovación** y **Aprendizaje**. Puntos extra por **diseño y usabilidad**.
No puntúan la calidad del código ni el pitch → **demo funcionando > diapositivas**.

**Regla de IA:** se puede usar IA como ayuda, pero **no para generar directamente el código final**; todo el equipo debe entender el código.
