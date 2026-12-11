# 06 · Plan de trabajo

**Fin del hacking:** domingo 13/12 a las **12:00**. DemoFair a las 13:30. El campus cierra a las 23:00 cada noche.

## Alcance por niveles

| Nivel | Qué | Si solo llegamos aquí… |
|---|---|---|
| 🥉 **MVP** | Eventos N/R/D + visualización de trayectorias + línea base ΔFS | Ya es una solución parcial válida según el propio reto |
| 🥈 **Objetivo** | Modelo dinámico (Cox por causa) + ventana segura + vista consulta + evaluación vs. línea base | Proyecto completo y defendible |
| 🥇 **Extra** | Gradient boosting + SHAP, vista paciente, máquina del tiempo, validación dejando fuera ensayos, voz | Lo que nos diferencia |

## Calendario

| Cuándo | Datos y eventos | Modelado | Interfaz y producto | Clínica y demo |
|---|---|---|---|---|
| **Vie noche** | Datos sintéticos con formato PRO-ACT; esqueleto de carga | Leer sobre landmarking y Cox por causa | Bocetos de las vistas | Preguntas al IDIBELL; validar definiciones |
| **Sáb mañana** | Cargar datos reales; eventos N/R/D; tabla de visitas | Línea base ΔFS | Esqueleto Streamlit con trayectorias | Textos de la vista paciente |
| **Sáb tarde** | Variables por visita (sin mirar al futuro) | Cox por causa + incidencia acumulada + `P(R antes que N)` | Curvas de riesgo + ventana segura + semáforo | Revisar con mentor clínico |
| **Sáb noche** | Análisis de sensibilidad | Evaluación: C-index, AUC, calibración; extra GBM | Máquina del tiempo; vista paciente | Diapositiva de resultados |
| **Dom mañana** | Congelar datos sintéticos de la demo | Figuras finales | Pulir y probar | **Ensayo de la demo ×3**; Devpost |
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

## Preguntas para el IDIBELL (hacer ya)

1. ¿Validan nuestras definiciones de N (ítem 3 ≤ 1 o 5b) y R (ítem 12 ≤ 3)? ¿Prefieren FVC < 50 % u ortopnea para R?
2. ¿Qué horizonte es útil clínicamente: 3, 6 o 12 meses?
3. ¿Tratamos la muerte como evento competidor?
4. ¿Qué variables usa Lizio et al. 2026? ¿Tienen el artículo?
5. ¿Qué querría ver un neurólogo en pantalla en una consulta de 15 minutos?
6. ¿Los datos que nos facilitan tienen las mismas condiciones que PRO-ACT (prohibición de IA)?

## Entrega (obligatorio para premio y créditos)
- [ ] Proyecto subido a **Devpost** de la edición.
- [ ] Repositorio con README actualizado (sin datos reales).
- [ ] Defensa presencial en la DemoFair.
