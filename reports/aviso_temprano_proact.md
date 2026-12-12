# ¿Cuánto antes habría avisado Atempo? · modelo v8 · PRO-ACT

Simulación retrospectiva en los **pacientes de prueba** (el modelo no los ha visto). En cada visita el modelo solo usa el pasado. **Aviso** = primera visita con riesgo de sonda a 6 meses ≥ umbral; **útil** si llega ≥ 1 mes antes del evento. «Tarde» = FVC < 50 % en los 4 meses previos al evento (guías). Umbral por relación de daños 4:1 → **20%**. IC 95 % por bootstrap de pacientes. Solo cifras agregadas.

![Aviso temprano](figures/aviso_temprano_proact.png)

## A · gastrostomía real · 71 pacientes

- Aviso útil (≥ 1 mes antes): **46 %** (IC 95 % 35-58 %), con una antelación mediana de **2.8 meses** (p25-p75: 1.8-4.6).
- FVC mediana en el aviso: **57 %** · cuando ocurrió de verdad: **51 %**.
- En la realidad llegaron tarde (FVC < 50 %) el **47 %**. De ellos, Atempo habría avisado con FVC ≥ 50 % al **19 %** (IC 95 % 7-33 %).

Con otras relaciones de daños:

|   relacion_danos |   umbral |   pacientes |   aviso_util_% |   antelacion_mediana_meses |   antelacion_p25 |   antelacion_p75 |   FVC_en_el_aviso |   FVC_en_la_realidad |   tarde_en_la_realidad_% |   de_los_tarde_aviso_con_FVC>=50_% |
|-----------------:|---------:|------------:|---------------:|---------------------------:|-----------------:|-----------------:|------------------:|---------------------:|-------------------------:|-----------------------------------:|
|                2 |     0.33 |          71 |          29.58 |                       2.5  |             1.45 |             4.57 |             52    |                 50.6 |                    47.06 |                              18.75 |
|                3 |     0.25 |          71 |          40.85 |                       2.76 |             1.48 |             4.3  |             52    |                 50.6 |                    47.06 |                              18.75 |
|                4 |     0.2  |          71 |          46.48 |                       2.76 |             1.77 |             4.57 |             57.17 |                 50.6 |                    47.06 |                              18.75 |
|                6 |     0.14 |          71 |          61.97 |                       2.5  |             1.47 |             4.24 |             57.44 |                 50.6 |                    47.06 |                              28.12 |
|                9 |     0.1  |          71 |          77.46 |                       2.76 |             1.74 |             4.88 |             59    |                 50.6 |                    47.06 |                              37.5  |

## B · evento N (regla) · 334 pacientes

- Aviso útil (≥ 1 mes antes): **76 %** (IC 95 % 72-80 %), con una antelación mediana de **4.4 meses** (p25-p75: 2.9-7.0).
- FVC mediana en el aviso: **68 %** · cuando ocurrió de verdad: **47 %**.
- En la realidad llegaron tarde (FVC < 50 %) el **55 %**. De ellos, Atempo habría avisado con FVC ≥ 50 % al **49 %** (IC 95 % 41-56 %).

Con otras relaciones de daños:

|   relacion_danos |   umbral |   pacientes |   aviso_util_% |   antelacion_mediana_meses |   antelacion_p25 |   antelacion_p75 |   FVC_en_el_aviso |   FVC_en_la_realidad |   tarde_en_la_realidad_% |   de_los_tarde_aviso_con_FVC>=50_% |
|-----------------:|---------:|------------:|---------------:|---------------------------:|-----------------:|-----------------:|------------------:|---------------------:|-------------------------:|-----------------------------------:|
|                2 |     0.33 |         334 |          55.09 |                       4.14 |             2.76 |             6.23 |             64    |                   47 |                     55.2 |                              29.22 |
|                3 |     0.25 |         334 |          66.77 |                       4.5  |             2.76 |             6.62 |             67    |                   47 |                     55.2 |                              39.61 |
|                4 |     0.2  |         334 |          76.05 |                       4.37 |             2.89 |             6.99 |             67.58 |                   47 |                     55.2 |                              48.7  |
|                6 |     0.14 |         334 |          84.73 |                       5.29 |             3.1  |             8.16 |             69    |                   47 |                     55.2 |                              57.79 |
|                9 |     0.1  |         334 |          91.32 |                       5.98 |             3.65 |             8.9  |             70.12 |                   47 |                     55.2 |                              70.13 |

## El coste: ¿cuántos avisos acaban en sonda?

Primer aviso de cada paciente de prueba; evaluable si en los 12 meses siguientes tuvo el evento N, falleció o siguió en seguimiento.

|   relacion_danos |   umbral |   pacientes_con_algun_aviso_% |   avisos_evaluables |   acaban_en_sonda_12m_% |   fallecen_sin_sonda_12m_% |
|-----------------:|---------:|------------------------------:|--------------------:|------------------------:|---------------------------:|
|                2 |     0.33 |                         22.02 |                 282 |                   69.5  |                      25.53 |
|                3 |     0.25 |                         28.59 |                 355 |                   65.07 |                      27.89 |
|                4 |     0.2  |                         33.05 |                 404 |                   64.11 |                      27.23 |
|                6 |     0.14 |                         40.58 |                 470 |                   58.72 |                      28.51 |
|                9 |     0.1  |                         48.81 |                 537 |                   53.07 |                      29.05 |

## Cómo leerlo

- Es una **simulación con datos de ensayos clínicos**, no un estudio de impacto: no sabemos si el equipo habría actuado con el aviso. Sí muestra que la información para adelantar la conversación estaba en los datos.
- La FVC del aviso es la última medida en esa visita (o antes); la de la realidad, la última en los 4 meses previos al evento.
- Un aviso que no acaba en sonda en 12 meses no es necesariamente un error: puede acabar después, o el paciente puede fallecer antes (riesgo competitivo).

