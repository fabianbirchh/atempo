# ¿Cuánto antes habría avisado PEGasus? · modelo e0_raw_tmp · PRO-ACT

Simulación retrospectiva en los **pacientes de prueba** (el modelo no los ha visto). En cada visita el modelo solo usa el pasado. **Aviso** = primera visita con riesgo de sonda a 6 meses ≥ umbral; **útil** si llega ≥ 1 mes antes del evento. «Tarde» = FVC < 50 % en los 4 meses previos al evento (guías). Umbral por relación de daños 4:1 → **20%**. IC 95 % por bootstrap de pacientes. Solo cifras agregadas.

![Aviso temprano](figures/aviso_temprano_proact.png)

## A · gastrostomía real · 71 pacientes

- Aviso útil (≥ 1 mes antes): **48 %** (IC 95 % 37-59 %), con una antelación mediana de **2.6 meses** (p25-p75: 1.7-4.5).
- FVC mediana en el aviso: **55 %** · cuando ocurrió de verdad: **51 %**.
- En la realidad llegaron tarde (FVC < 50 %) el **47 %**. De ellos, PEGasus habría avisado con FVC ≥ 50 % al **19 %** (IC 95 % 7-33 %).

Con otras relaciones de daños:

|   relacion_danos |   umbral |   pacientes |   aviso_util_% |   antelacion_mediana_meses |   antelacion_p25 |   antelacion_p75 |   FVC_en_el_aviso |   FVC_en_la_realidad |   tarde_en_la_realidad_% |   de_los_tarde_aviso_con_FVC>=50_% |
|-----------------:|---------:|------------:|---------------:|---------------------------:|-----------------:|-----------------:|------------------:|---------------------:|-------------------------:|-----------------------------------:|
|                2 |     0.33 |          71 |          25.35 |                       2.5  |             1.37 |             4.2  |             54    |                 50.6 |                    47.06 |                              18.75 |
|                3 |     0.25 |          71 |          38.03 |                       2.96 |             2.04 |             4.43 |             52    |                 50.6 |                    47.06 |                              18.75 |
|                4 |     0.2  |          71 |          47.89 |                       2.64 |             1.65 |             4.51 |             54.59 |                 50.6 |                    47.06 |                              18.75 |
|                6 |     0.14 |          71 |          64.79 |                       2.35 |             1.53 |             3.69 |             56.08 |                 50.6 |                    47.06 |                              31.25 |
|                9 |     0.1  |          71 |          74.65 |                       2.96 |             1.77 |             5.32 |             61    |                 50.6 |                    47.06 |                              37.5  |

## B · evento N (regla) · 334 pacientes

- Aviso útil (≥ 1 mes antes): **74 %** (IC 95 % 69-78 %), con una antelación mediana de **4.6 meses** (p25-p75: 3.0-7.2).
- FVC mediana en el aviso: **67 %** · cuando ocurrió de verdad: **47 %**.
- En la realidad llegaron tarde (FVC < 50 %) el **55 %**. De ellos, PEGasus habría avisado con FVC ≥ 50 % al **45 %** (IC 95 % 37-53 %).

Con otras relaciones de daños:

|   relacion_danos |   umbral |   pacientes |   aviso_util_% |   antelacion_mediana_meses |   antelacion_p25 |   antelacion_p75 |   FVC_en_el_aviso |   FVC_en_la_realidad |   tarde_en_la_realidad_% |   de_los_tarde_aviso_con_FVC>=50_% |
|-----------------:|---------:|------------:|---------------:|---------------------------:|-----------------:|-----------------:|------------------:|---------------------:|-------------------------:|-----------------------------------:|
|                2 |     0.33 |         334 |          53.89 |                       4.02 |             2.3  |             6.12 |             62    |                   47 |                     55.2 |                              27.92 |
|                3 |     0.25 |         334 |          65.27 |                       4.22 |             2.76 |             6.43 |             66    |                   47 |                     55.2 |                              36.36 |
|                4 |     0.2  |         334 |          74.25 |                       4.57 |             2.99 |             7.24 |             67    |                   47 |                     55.2 |                              44.81 |
|                6 |     0.14 |         334 |          85.63 |                       5.42 |             3    |             8.21 |             69    |                   47 |                     55.2 |                              60.39 |
|                9 |     0.1  |         334 |          91.62 |                       5.98 |             3.54 |             8.95 |             70.25 |                   47 |                     55.2 |                              71.43 |

## El coste: ¿cuántos avisos acaban en sonda?

Primer aviso de cada paciente de prueba; evaluable si en los 12 meses siguientes tuvo el evento N, falleció o siguió en seguimiento.

|   relacion_danos |   umbral |   pacientes_con_algun_aviso_% |   avisos_evaluables |   acaban_en_sonda_12m_% |   fallecen_sin_sonda_12m_% |
|-----------------:|---------:|------------------------------:|--------------------:|------------------------:|---------------------------:|
|                2 |     0.33 |                         20.8  |                 270 |                   72.59 |                      22.96 |
|                3 |     0.25 |                         27.27 |                 349 |                   65.04 |                      27.51 |
|                4 |     0.2  |                         32.25 |                 394 |                   63.71 |                      27.16 |
|                6 |     0.14 |                         41.06 |                 471 |                   59.45 |                      28.45 |
|                9 |     0.1  |                         49.07 |                 544 |                   52.21 |                      28.68 |

## Cómo leerlo

- Es una **simulación con datos de ensayos clínicos**, no un estudio de impacto: no sabemos si el equipo habría actuado con el aviso. Sí muestra que la información para adelantar la conversación estaba en los datos.
- La FVC del aviso es la última medida en esa visita (o antes); la de la realidad, la última en los 4 meses previos al evento.
- Un aviso que no acaba en sonda en 12 meses no es necesariamente un error: puede acabar después, o el paciente puede fallecer antes (riesgo competitivo).

