# 06 · Plan de trabajo

**Fin del hacking:** domingo 13/12 a las **12:00**. DemoFair a las 13:30. El campus cierra a las 23:00 cada noche.

## Alcance por niveles

| Nivel | Qué | Si solo llegamos aquí… |
|---|---|---|
| 🥉 **MVP** | Eventos N/R/D + línea base ΔFS + **app con lista de pacientes, ficha con trayectoria y "nueva visita"** (SQLite) | Ya es una solución parcial válida y parece una herramienta real |
| 🥈 **Objetivo** | **Cox por causa con LASSO** entrenado y guardado + pronóstico al añadir visita + ventana segura + nivel de alerta + **métricas clínicas** (C-index, calibración, curva de decisión, sensibilidad) + **explicación con plantillas** para médico/paciente/familia | Proyecto completo y defendible |
| 🥇 **Extra** | **Narrador LLM** (Gemini / Ollama) · **modelo adaptativo** (versiones, reentreno, promover) · máquina del tiempo · simulador "¿y si…?" · PDF · validación dejando fuera ensayos · voz | Lo que nos diferencia |

> Orden de prioridad si el tiempo aprieta: **modelo + métricas** > **app con pacientes y visitas** > **explicación con plantillas** > narrador LLM > modelo adaptativo > resto.

## Calendario

| Cuándo | Datos y eventos | Modelado | Interfaz y producto | Clínica y demo |
|---|---|---|---|---|
| **Vie noche** | Datos sintéticos ✅; `load.py`; `events.py` (test en verde) | Leer sobre landmarking, Cox por causa y LASSO | `db.py` (esquema SQLite) + lista de pacientes | Preguntas al IDIBELL; validar definiciones |
| **Sáb mañana** | Cargar datos reales; tabla de eventos | `features.py`; línea base ΔFS | Ficha con trayectoria; formulario "nueva visita" | Textos de las plantillas (médico/paciente/familia) |
| **Sáb tarde** | Análisis de sensibilidad de eventos | Cox LASSO + incidencia acumulada + `P(R antes que N)`; `registry.py` (guardar v1) | `predict.py` conectado: pronóstico al guardar visita; ventana segura + nivel de alerta | `explain.py` con plantillas; revisar con mentor clínico |
| **Sáb noche** | — | `evaluate.py`: C-index, AUC, calibración, curva de decisión, umbral | Pantalla 🧠 Modelo; `narrator.py` (Gemini/Ollama) | Diapositiva de resultados |
| **Dom mañana** | Congelar BD de demo | `retrain.py` (v2 vs. v1, promover) si da tiempo | Pulir; máquina del tiempo si da tiempo | **Ensayo de la demo ×3**; vídeo de respaldo; Devpost |
| **Dom 12:00** | 🛑 Fin del hacking | | | |

## Puntos de control

- **Sáb 13:00:** ¿tenemos la tabla de eventos? Si no, recortar: seguir con lo que haya y simplificar las definiciones.
- **Sáb 20:00:** ¿el modelo principal da curvas? Si no, usar la proyección de trayectorias como modelo.
- **Dom 10:00:** **congelar funcionalidades**. Solo errores y demo.

## Riesgos

| Riesgo | Probabilidad | Plan B |
|---|---|---|
| Los datos reales llegan tarde | Media | Todo funciona con sintéticos; los reales se enchufan cambiando la ruta |
| Limpieza de PRO-ACT más larga de lo esperado | Alta | Limitar a las tablas mínimas (ALSFRS, FVC, peso, historia, muerte) |
| El modelo no supera la línea base | Media | Contarlo con honestidad; el valor está en la herramienta y la evaluación |
| La demo falla en vivo | Baja | Grabar un vídeo de respaldo el domingo por la mañana |
| El LLM inventa cosas o no hay internet/clave | Media | *Prompt* cerrado + comprobación de cifras + **plantillas como plan B** |
| Demasiado alcance (app + modelo + LLM + adaptativo) | Alta | Respetar el orden de prioridad; el adaptativo y el LLM son extras |

## Preguntas para el IDIBELL

Ya respondidas por el material del reto ([09_novedades_slack.md](09_novedades_slack.md)):
- ✅ Definiciones de N (ítem 3 ≤ 1, 5b lo confirma) y R (ítem 12 ≤ 3): confirmadas.
- ✅ Muerte: sí, **evento competidor** (Aalen–Johansen, causa-específico, Fine–Gray).
- ✅ Lizio 2026: edad, subescala bulbar y FVC %, con la ecuación publicada. Artículo en la carpeta de bibliografía.
- ✅ Datos: recibidos por DM de djg. Son PRO-ACT, así que mismas condiciones.

Pendientes (preguntar a Alejandro en el canal del reto o en persona):
1. ¿Qué horizonte es útil clínicamente: 3, 6 o 12 meses?
2. ¿Podemos usar los valores del **ítem 3 previos al evento** como predictor de N? (Excluimos 5a/5b para N y el 12 para R.)
3. Para "necesidad" frente a "procedimiento": ¿les parece bien pérdida de peso ≥ 10 % y FVC < 50 %?
4. ¿Qué querría ver un neurólogo en pantalla en una consulta de 15 minutos?
5. ¿Es aceptable usar un LLM (externo o local) para **redactar** los resultados del modelo, sin enviarle datos de PRO-ACT?
6. ¿Podemos enseñar en la demo métricas de un modelo entrenado con PRO-ACT?

Mentor de estadística disponible: **Sergi Ramírez** (FIB), para dudas de supervivencia y riesgos competitivos.

## Entrega (obligatorio para premio y créditos)
- [ ] Proyecto subido a **Devpost** de la edición.
- [ ] Repositorio con README actualizado (sin datos reales).
- [ ] Defensa presencial en la DemoFair.
