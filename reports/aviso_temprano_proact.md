# ¿Cuánto antes habría avisado Atempo? · modelo v5 · PRO-ACT

Simulación retrospectiva en los **pacientes de prueba** (el modelo no los ha visto). En cada visita el modelo solo usa el pasado. **Aviso** = primera visita con riesgo de sonda a 6 meses ≥ umbral; **útil** si llega ≥ 1 mes antes del evento. «Tarde» = FVC < 50 % en los 4 meses previos al evento (guías). Umbral por relación de daños 4:1 → **20%**. IC 95 % por bootstrap de pacientes. Solo cifras agregadas.

![Aviso temprano](figures/aviso_temprano_proact.png)

## A · gastrostomía real · 71 pacientes

- Aviso útil (≥ 1 mes antes): **45 %** (IC 95 % 34-56 %), con una antelación mediana de **2.9 meses** (p25-p75: 1.8-4.9).
- FVC mediana en el aviso: **56 %** · cuando ocurrió de verdad: **51 %**.
- En la realidad llegaron tarde (FVC < 50 %) el **47 %**. De ellos, Atempo habría avisado con FVC ≥ 50 % al **19 %** (IC 95 % 7-33 %).

Con otras relaciones de daños:

|   relacion_danos |   umbral |   pacientes |   aviso_util_% |   antelacion_mediana_meses |   antelacion_p25 |   antelacion_p75 |   FVC_en_el_aviso |   FVC_en_la_realidad |   tarde_en_la_realidad_% |   de_los_tarde_aviso_con_FVC>=50_% |
|-----------------:|---------:|------------:|---------------:|---------------------------:|-----------------:|-----------------:|------------------:|---------------------:|-------------------------:|-----------------------------------:|
|                2 |     0.33 |          71 |          26.76 |                       2.04 |             1.35 |             3.91 |             52    |                 50.6 |                    47.06 |                              15.62 |
|                3 |     0.25 |          71 |          39.44 |                       2.86 |             1.72 |             4.37 |             52    |                 50.6 |                    47.06 |                              18.75 |
|                4 |     0.2  |          71 |          45.07 |                       2.86 |             1.8  |             4.91 |             55.5  |                 50.6 |                    47.06 |                              18.75 |
|                6 |     0.14 |          71 |          64.79 |                       2.41 |             1.45 |             4.11 |             56.08 |                 50.6 |                    47.06 |                              31.25 |
|                9 |     0.1  |          71 |          77.46 |                       2.76 |             1.74 |             4.88 |             59    |                 50.6 |                    47.06 |                              37.5  |

## B · evento N (regla) · 334 pacientes

- Aviso útil (≥ 1 mes antes): **75 %** (IC 95 % 70-79 %), con una antelación mediana de **4.4 meses** (p25-p75: 2.8-7.0).
- FVC mediana en el aviso: **67 %** · cuando ocurrió de verdad: **47 %**.
- En la realidad llegaron tarde (FVC < 50 %) el **55 %**. De ellos, Atempo habría avisado con FVC ≥ 50 % al **48 %** (IC 95 % 40-55 %).

Con otras relaciones de daños:

|   relacion_danos |   umbral |   pacientes |   aviso_util_% |   antelacion_mediana_meses |   antelacion_p25 |   antelacion_p75 |   FVC_en_el_aviso |   FVC_en_la_realidad |   tarde_en_la_realidad_% |   de_los_tarde_aviso_con_FVC>=50_% |
|-----------------:|---------:|------------:|---------------:|---------------------------:|-----------------:|-----------------:|------------------:|---------------------:|-------------------------:|-----------------------------------:|
|                2 |     0.33 |         334 |          52.69 |                       4.09 |             2.69 |             6.12 |             62.75 |                   47 |                     55.2 |                              26.62 |
|                3 |     0.25 |         334 |          65.27 |                       4.47 |             2.76 |             6.56 |             66    |                   47 |                     55.2 |                              38.96 |
|                4 |     0.2  |         334 |          74.55 |                       4.37 |             2.79 |             6.96 |             67    |                   47 |                     55.2 |                              48.05 |
|                6 |     0.14 |         334 |          85.03 |                       5.32 |             3.05 |             8.16 |             69    |                   47 |                     55.2 |                              59.09 |
|                9 |     0.1  |         334 |          91.92 |                       6.01 |             3.68 |             8.95 |             70.62 |                   47 |                     55.2 |                              70.78 |

## El coste: ¿cuántos avisos acaban en sonda?

Primer aviso de cada paciente de prueba; evaluable si en los 12 meses siguientes tuvo el evento N, falleció o siguió en seguimiento.

|   relacion_danos |   umbral |   pacientes_con_algun_aviso_% |   avisos_evaluables |   acaban_en_sonda_12m_% |   fallecen_sin_sonda_12m_% |
|-----------------:|---------:|------------------------------:|--------------------:|------------------------:|---------------------------:|
|                2 |     0.33 |                         20.85 |                 266 |                   71.05 |                      24.44 |
|                3 |     0.25 |                         27.53 |                 342 |                   66.37 |                      27.49 |
|                4 |     0.2  |                         32.47 |                 397 |                   64.23 |                      26.95 |
|                6 |     0.14 |                         40.9  |                 470 |                   58.72 |                      28.09 |
|                9 |     0.1  |                         49.97 |                 553 |                   51.72 |                      28.57 |

## Cómo leerlo

- Es una **simulación con datos de ensayos clínicos**, no un estudio de impacto: no sabemos si el equipo habría actuado con el aviso. Sí muestra que la información para adelantar la conversación estaba en los datos.
- La FVC del aviso es la última medida en esa visita (o antes); la de la realidad, la última en los 4 meses previos al evento.
- Un aviso que no acaba en sonda en 12 meses no es necesariamente un error: puede acabar después, o el paciente puede fallecer antes (riesgo competitivo).

