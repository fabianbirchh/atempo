# 09 · Novedades del Slack y del material del reto (11/12, noche)

Resumen de lo que ha pasado en el Slack de bitsxLaMarató 2026 y de las dos presentaciones del reto que compartió el mentor (Dr. Alejandro Caravaca, IDIBELL). Lo que cambia nuestro plan está marcado con 🔴.

---

## 1. Datos: 🔴 ya los tenemos

- **djg (organización) nos ha enviado por mensaje directo** dos archivos:
  - `2026_07_28_PROACT_ALL_FORMS.zip`: copia de PRO-ACT (todas las tablas, versión del 28/07/2026).
  - `VOC-ALS.xlsx`: datos clínicos y acústicos de VOC-ALS.
- Cómo se consiguen (lo dicen en el canal del reto): registrarse en PRO-ACT y **pedir una copia por DM a Alejandro o a djg**. Para VOC-ALS, registrarse en Synapse (suele ser automático) o pedirles una copia.
- ⚠️ **Nada en GitHub.** Sobre IA: la organización autorizó (11/12) usar IA para analizar los datos, revisando y comprobando los resultados. Ver [03_datos.md](03_datos.md) y el protocolo de [07_guia_desarrollo.md §5](07_guia_desarrollo.md).

**Qué hacer:** quien tiene acceso descarga los dos archivos desde Slack y los descomprime en `data/raw/` **de su portátil**. Después, verificar los nombres reales de tablas y columnas y ajustar `load.py` (issue #1 y #11).

## 2. Lo que dice PRO-ACT por dentro (presentación larga)

- 13.717 pacientes, 44 ensayos de fase II/III, más de 18 millones de datos longitudinales. De media se pierde ≈ 1 punto de ALSFRS-R al mes.
- **Sí hay:** ALSFRS y ALSFRS-R, peso, capacidad vital, analíticas, tratamientos y supervivencia.
- 🔴 **No hay:** fechas de gastrostomía ni de VNI, fechas de calendario (el tiempo es relativo al inicio del ensayo), centro ni país. → Los eventos **solo** se pueden deducir de la escala, como ya planeábamos.
- 🔴 **Criterios de entrada típicos de los ensayos:** 18–75 años, menos de 36 meses de enfermedad, **capacidad vital ≥ 70 %**, **ítem 3 y ítem 12 ≥ 3**. Casi nadie entra con sonda ni con VNI, así que habrá muy pocos eventos en la primera visita (mejor para predecir) y la población será más leve que la de la consulta.

## 3. Lo que nos piden, confirmado (presentación corta)

1. **Predecir la nutrición:** cuándo empiezan los problemas nutricionales importantes (ALSFRS-R, peso, función respiratoria…).
2. **Predecir la respiración:** cuándo se llega a criterios de VNI **y si será antes que los problemas nutricionales**.
3. **Actualizar en cada visita** con toda la información acumulada.
4. **Hacerlo entendible** para neurólogo, paciente y familia (app, panel, visualización…).

> "Qualsevol enfocament val… i les solucions parcials també compten." Encaja con nuestro plan por niveles.

Definiciones oficiales de la diapositiva (coinciden con las nuestras):
- **Gastrostomía:** ítem 3 ≤ 1 (alimentación por sonda); el paso de 5a a 5b lo confirma.
- **VNI:** ítem 12 ≤ 3 (uso de BiPAP; 0 = ventilación invasiva).
- Ojo: **censura por intervalos** entre visitas.

## 4. 🔴 Los biaixos que el mentor espera que tratemos

Esto es lo que más pesa: es literalmente cómo nos van a juzgar desde el lado clínico.

| Trampa | Qué hacemos | Dónde |
|---|---|---|
| **Riesgos competitivos.** Tratar la muerte como censura (1 − Kaplan–Meier) sobreestima el riesgo. "¿Se deteriorará antes la respiración?" *es* una pregunta de riesgos competitivos | Incidencia acumulada con **Aalen–Johansen**; Cox por causa (ya previsto); Fine–Gray como alternativa | [02 §4–5](02_enfoque.md) |
| **Censura** por la derecha, por abandono (no es al azar: se va quien empeora) y por intervalos | Supervivencia con censura; sensibilidad con punto medio del intervalo | [02 §1](02_enfoque.md) |
| **Truncamiento por la izquierda:** solo vemos a quien sobrevive y está lo bastante bien para entrar | **Entrada retardada** si el eje es "tiempo desde inicio de síntomas"; **tiempo cero bien definido** | [02 §2](02_enfoque.md) |
| **La etiqueta es una decisión, no biología:** el ítem 3 ≤ 1 y el 5b dicen que *lleva* sonda; el 12 ≤ 3, que *usa* BiPAP. Miden tratamientos recibidos, no necesidad. Hay personas que no la quieren | Decirlo claro y **decidir qué predice el modelo**: el procedimiento (principal) y, como análisis secundario, la necesidad (pérdida de peso ≥ 10 %, FVC < 50 %) | [02 §1](02_enfoque.md), [05](05_etica.md) |
| **Fugas de información:** tiempo cero mezclado, partición por visita, pendientes calculadas con todo el seguimiento, **usar el ítem 5b para predecir gastrostomía o el ítem 12 para predecir VNI** | Partir por paciente; solo datos pasados; **excluir de las variables los ítems que definen el evento** | [02 §3](02_enfoque.md) |
| **Representatividad:** paciente de ensayo ≠ paciente de consulta (más joven, más hombres, más inicio espinal; supervivencia 3,9 vs. 2,6 años) | Limitación explícita; evaluación por subgrupos | [05](05_etica.md) |
| **Deriva temporal:** la atención cambia con los años | PRO-ACT no tiene fechas de calendario → no hay validación temporal real; usamos **validación por ensayos** (interna-externa) | [02 §5](02_enfoque.md) |

**El total de la ALSFRS-R engaña:** dos pacientes con 36 puntos pueden tener perfiles opuestos. Usar **subescalas antes que el total**: la **bulbar** para la gastrostomía y la **respiratoria** para la VNI.

**Validación que piden** (guía **TRIPOD+AI**): discriminación (índice C, AUC dependiente del tiempo), **calibración en cada horizonte** ("¿un 30 % es un 30 %?") y **utilidad** (beneficio neto, curvas de decisión). Validación interna por paciente, interna-externa por subgrupos y, si se pudiera, externa. Predicción dinámica con *landmarking* o modelos conjuntos.

### Las 6 preguntas del mentor antes de entregar

Las ponemos en el README y en Devpost con nuestra respuesta a cada una:

1. ¿Cuál es mi tiempo cero?
2. ¿Quién falta en mis datos?
3. ¿Cómo trato la censura y los riesgos competitivos?
4. ¿Predigo una necesidad o una decisión?
5. ¿He partido por paciente y sin mirar al futuro?
6. ¿Calibra, y servirá fuera de PRO-ACT?

## 5. Estado del arte (para compararnos)

| Modelo | Qué hace | Resultado |
|---|---|---|
| **ENCALS** (Westeneng 2018) | Supervivencia, 8 predictores al diagnóstico | Índice C 0,78 en validación externa |
| **Reto DREAM** (Küffner 2015) | Progresión con 1.822 pacientes de PRO-ACT | Los mejores algoritmos superaron a los clínicos |
| **Lizio et al. 2026** | Gastrostomía a 6 meses, 263 + 116 pacientes, regresión logística | Índice C 0,91 (ver abajo) |

**El hueco, según el mentor:** predicciones hechas **una sola vez**, con nutrición y respiración **por separado**. Es exactamente lo que cubre PEGasus (dinámico + las dos a la vez).

### 🔴 Línea base de la literatura: el modelo AF-PM de Lizio 2026

El artículo publica la ecuación (tabla 3), así que la podemos **reproducir y validar externamente en PRO-ACT**, cosa que los autores no hicieron:

```
logit P(gastrostomía en 6 meses) = 3,324 + 0,073 · edad − 0,694 · subescala bulbar − 0,032 · FVC %
```

- Variables: edad en la evaluación, subescala bulbar de la ALSFRS-R (ítems 1–3, 0–12), FVC % sentado.
- En su cohorte: Brier 0,123; índice C 0,91 (0,906 corregido); punto de corte 0,578 → sensibilidad 83 %, especificidad 87 %.
- Sus pacientes son de consulta (no de ensayo) y **excluyen a quien ya tenía PEG**. En PRO-ACT esperamos que rinda peor: medirlo ya es un resultado.
- Su "evento" es la colocación real de la PEG; el nuestro, el ítem 3 ≤ 1 o 5b. Decirlo al comparar.

Es una **línea base estática a 6 meses**. Nuestro modelo debe superarla o, al menos, igualarla añadiendo lo que ella no da: actualización por visita, respiración y riesgo competitivo.

## 6. Bibliografía compartida por el mentor

Carpeta de Drive del canal del reto (PDF): Lizio 2026, guía **EAN 2024** (Van Damme), **ALSFRS-R** (escala completa), estadiajes **King's** y **MiToS**, **PRO-ACT** (Zach 2015), Chiò 2009, Caravaca Puchades 2024, McFarlane 2024. Referencias completas en la última diapositiva de la presentación larga.

Datos de la guía EAN útiles para la app: hablar de la gastrostomía **pronto y periódicamente**; si ya hay insuficiencia respiratoria, **primero la VNI**; **4 % de mortalidad a 30 días** tras la gastrostomía (estudio ProGas); **ninguna guía da un umbral numérico único**: es una decisión compartida, "y aquí un modelo puede ayudar".

Estadiajes **King's** y **MiToS**: fáciles de calcular a partir de la ALSFRS-R y conocidos por los neurólogos → buen candidato a variable y a mostrar en la ficha del paciente.

## 7. Otras cosas del Slack

- **Horario:** el hacking empezó el viernes a las 19:59; **entrega en Devpost hasta el domingo a las 12:00**. La contraseña del wifi y el horario están en la página **Live** del evento.
- **Canales útiles:** `#anuncis` (oficial), `#ajuda` (dudas a la organización), `#mentors`, `#repte-menjar-i-respirar-amb-seguretat` (el nuestro).
- **Mentores tecnológicos** disponibles para todos los retos: Sergi Ramírez (IA, ciencia de datos y **estadística**, doctorando y docente de la FIB: el más útil para supervivencia), Joan Pascual (DevOps), Pedro (UPC/BSC, MareNostrum).
- **MareNostrum 5** disponible (CPU y GPU) pidiendo acceso por formulario en `#ajuda`. **No lo necesitamos:** Cox y gradient boosting sobre PRO-ACT corren en un portátil. Además, subir PRO-ACT a otra máquina choca con sus condiciones.
