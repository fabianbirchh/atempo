# ¿Cuánto antes habría avisado Atempo? · modelo v6 · PRO-ACT

Simulación retrospectiva en los **pacientes de prueba** (el modelo no los ha visto). En cada visita el modelo solo usa el pasado. **Aviso** = primera visita con riesgo de sonda a 6 meses ≥ umbral; **útil** si llega ≥ 1 mes antes del evento. «Tarde» = FVC < 50 % en los 4 meses previos al evento (guías). Umbral por relación de daños 4:1 → **20%**. IC 95 % por bootstrap de pacientes. Solo cifras agregadas.

![Aviso temprano](figures/aviso_temprano_proact.png)

## A · gastrostomía real · 71 pacientes

- Aviso útil (≥ 1 mes antes): **51 %** (IC 95 % 39-62 %), con una antelación mediana de **2.6 meses** (p25-p75: 1.6-4.4).
- FVC mediana en el aviso: **56 %** · cuando ocurrió de verdad: **51 %**.
- En la realidad llegaron tarde (FVC < 50 %) el **47 %**. De ellos, Atempo habría avisado con FVC ≥ 50 % al **19 %** (IC 95 % 7-33 %).

Con otras relaciones de daños:

|   relacion_danos |   umbral |   pacientes |   aviso_util_% |   antelacion_mediana_meses |   antelacion_p25 |   antelacion_p75 |   FVC_en_el_aviso |   FVC_en_la_realidad |   tarde_en_la_realidad_% |   de_los_tarde_aviso_con_FVC>=50_% |
|-----------------:|---------:|------------:|---------------:|---------------------------:|-----------------:|-----------------:|------------------:|---------------------:|-------------------------:|-----------------------------------:|
|                2 |     0.33 |          71 |          36.62 |                       2.6  |             1.48 |             4.5  |             52    |                 50.6 |                    47.06 |                              18.75 |
|                3 |     0.25 |          71 |          43.66 |                       2.96 |             2.04 |             4.45 |             59    |                 50.6 |                    47.06 |                              18.75 |
|                4 |     0.2  |          71 |          50.7  |                       2.64 |             1.6  |             4.39 |             55.5  |                 50.6 |                    47.06 |                              18.75 |
|                6 |     0.14 |          71 |          69.01 |                       2.5  |             1.51 |             3.81 |             56.28 |                 50.6 |                    47.06 |                              34.38 |
|                9 |     0.1  |          71 |          83.1  |                       2.53 |             1.74 |             5.37 |             60.71 |                 50.6 |                    47.06 |                              37.5  |

## B · evento N (regla) · 334 pacientes

- Aviso útil (≥ 1 mes antes): **81 %** (IC 95 % 76-85 %), con una antelación mediana de **4.7 meses** (p25-p75: 2.9-8.0).
- FVC mediana en el aviso: **68 %** · cuando ocurrió de verdad: **47 %**.
- En la realidad llegaron tarde (FVC < 50 %) el **55 %**. De ellos, Atempo habría avisado con FVC ≥ 50 % al **54 %** (IC 95 % 46-61 %).

Con otras relaciones de daños:

|   relacion_danos |   umbral |   pacientes |   aviso_util_% |   antelacion_mediana_meses |   antelacion_p25 |   antelacion_p75 |   FVC_en_el_aviso |   FVC_en_la_realidad |   tarde_en_la_realidad_% |   de_los_tarde_aviso_con_FVC>=50_% |
|-----------------:|---------:|------------:|---------------:|---------------------------:|-----------------:|-----------------:|------------------:|---------------------:|-------------------------:|-----------------------------------:|
|                2 |     0.33 |         334 |          60.78 |                       4.27 |             2.76 |             6.32 |             65    |                   47 |                     55.2 |                              35.06 |
|                3 |     0.25 |         334 |          71.56 |                       4.43 |             2.79 |             6.95 |             67    |                   47 |                     55.2 |                              46.1  |
|                4 |     0.2  |         334 |          80.54 |                       4.66 |             2.89 |             7.98 |             68    |                   47 |                     55.2 |                              53.9  |
|                6 |     0.14 |         334 |          88.02 |                       5.63 |             3.19 |             8.21 |             69.21 |                   47 |                     55.2 |                              63.64 |
|                9 |     0.1  |         334 |          93.11 |                       6.08 |             3.68 |             9.07 |             70.62 |                   47 |                     55.2 |                              71.43 |

## El coste: ¿cuántos avisos acaban en sonda?

Primer aviso de cada paciente de prueba; evaluable si en los 12 meses siguientes tuvo el evento N, falleció o siguió en seguimiento.

|   relacion_danos |   umbral |   pacientes_con_algun_aviso_% |   avisos_evaluables |   acaban_en_sonda_12m_% |   fallecen_sin_sonda_12m_% |
|-----------------:|---------:|------------------------------:|--------------------:|------------------------:|---------------------------:|
|                2 |     0.33 |                         24.83 |                 315 |                   68.25 |                      26.67 |
|                3 |     0.25 |                         31.14 |                 381 |                   64.57 |                      27.3  |
|                4 |     0.2  |                         36.39 |                 435 |                   62.3  |                      27.13 |
|                6 |     0.14 |                         43.98 |                 500 |                   56.4  |                      28.2  |
|                9 |     0.1  |                         51.56 |                 566 |                   51.24 |                      28.45 |

## Cómo leerlo

- Es una **simulación con datos de ensayos clínicos**, no un estudio de impacto: no sabemos si el equipo habría actuado con el aviso. Sí muestra que la información para adelantar la conversación estaba en los datos.
- La FVC del aviso es la última medida en esa visita (o antes); la de la realidad, la última en los 4 meses previos al evento.
- Un aviso que no acaba en sonda en 12 meses no es necesariamente un error: puede acabar después, o el paciente puede fallecer antes (riesgo competitivo).

