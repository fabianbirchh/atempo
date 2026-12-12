# ¿Dónde poner el rojo y el amarillo para avisar A TIEMPO? · modelo v8 · proact

![Umbrales a tiempo](figures/umbrales_a_tiempo_proact.png)

Por **paciente** (no por visita). **A tiempo** = primer aviso ≥ 1 mes antes de la sonda y con la FVC ≥ 50 % (guías; si esa visita no tiene FVC, la siguiente medida). Mismas reglas que el nivel de alerta de la app (rojo: riesgo ≥ umbral o ventana ≤ 3 m; amarillo: riesgo ≥ umbral o ventana ≤ 6 m). Umbrales **elegidos con predicciones fuera de pliegue del entrenamiento** (7172 pacientes, 1260 con sonda); cifras de la tabla, en **prueba** (1793 pacientes, 334 con sonda). IC 95 %: bootstrap de pacientes (300).

**Beneficio neto por paciente** con relación de daños N:1: `(avisados a tiempo − falsas alarmas / N) / pacientes`. Falsa alarma = aviso a quien no llega a necesitar la sonda (fallece sin ella o sigue ≥ 12 m sin ella); quien la necesita más tarde no cuenta como falsa alarma. El óptimo con datos es el umbral que lo maximiza.

## 🔴 Rojo: fórmula frente a óptimo con datos

| regla                                          | relacion    | umbral   | IC95   |   detecta_% |   a_tiempo_% |   pacientes_con_aviso_% |   avisos_por_sonda |
|:-----------------------------------------------|:------------|:---------|:-------|------------:|-------------:|------------------------:|-------------------:|
| Actual (app): rojo 20%                         | 4:1 fórmula | 20.0%    | —      |        79   |         56.9 |                    41.4 |                1.8 |
| Daños 2:1 · fórmula 1/(1+N)                    | 2:1         | 33.3%    | —      |        61.7 |         39.8 |                    32.6 |                1.8 |
| Daños 2:1 · óptimo con datos (BN por paciente) | 2:1         | 7.5%     | 7%-13% |        94.3 |         76.9 |                    59.3 |                2.1 |
| Daños 3:1 · fórmula 1/(1+N)                    | 3:1         | 25.0%    | —      |        71   |         50   |                    37.7 |                1.8 |
| Daños 3:1 · óptimo con datos (BN por paciente) | 3:1         | 7.5%     | 6%-8%  |        94.3 |         76.9 |                    59.3 |                2.1 |
| Daños 4:1 · fórmula 1/(1+N)                    | 4:1         | 20.0%    | —      |        79   |         56.9 |                    41.4 |                1.8 |
| Daños 4:1 · óptimo con datos (BN por paciente) | 4:1         | 6.0%     | 4%-8%  |        95.8 |         80.5 |                    64.1 |                2.3 |
| Daños 6:1 · fórmula 1/(1+N)                    | 6:1         | 14.3%    | —      |        85.6 |         64.7 |                    47.1 |                1.9 |
| Daños 6:1 · óptimo con datos (BN por paciente) | 6:1         | 4.5%     | 4%-5%  |        96.7 |         83.2 |                    69.2 |                2.4 |
| Daños 9:1 · fórmula 1/(1+N)                    | 9:1         | 10.0%    | —      |        91.6 |         72.5 |                    54.6 |                2   |
| Daños 9:1 · óptimo con datos (BN por paciente) | 9:1         | 4.0%     | 3%-4%  |        96.7 |         84.4 |                    71.1 |                2.5 |

## 🟡 Amarillo

Techo: avisando con cualquier riesgo, rojo + amarillo llega a tiempo al **84 %** (entrenamiento; el resto ya llega con FVC < 50 % o sin margen). Umbral amarillo más alto que consigue ≥ 90% de ese techo: **6.0%** (IC 95 % 4.5%-7.5%).

| | umbral | a tiempo (prueba) | detecta | pacientes con aviso | avisos por sonda |
|---|---|---|---|---|---|
| Actual | 10.0% | 77.8 % | 94.0 % | 65.3 % | 2.26 |
| Elegido con datos | 6.0% | 82.3 % | 96.7 % | 70.2 % | 2.45 |

## ¿Un umbral distinto según el tipo de inicio?

Elegido en entrenamiento dentro de cada grupo (relación 4:1), medido en prueba.

| grupo          |   pacientes_prueba |   con_sonda_prueba | rojo_optimo_4:1   | amarillo   |   a_tiempo_con_rojo_actual_% |   a_tiempo_con_su_rojo_% |   avisos_por_sonda_actual |   avisos_por_sonda_su_rojo |
|:---------------|-------------------:|-------------------:|:------------------|:-----------|-----------------------------:|-------------------------:|--------------------------:|---------------------------:|
| Inicio bulbar  |                356 |                153 | 7.0%              | 7.0%       |                         70.6 |                     79.7 |                       1.4 |                       1.66 |
| Inicio espinal |               1343 |                160 | 4.5%              | 4.5%       |                         40   |                     84.4 |                       2.3 |                       3.28 |

## La curva completa (prueba)

### Rojo

|   umbral |   detecta_% |   a_tiempo_% |   antelacion_mediana_meses |   pacientes_con_aviso_% |   aciertan_los_avisos_% |   avisos_por_sonda |   fallecen_sin_sonda_% |
|---------:|------------:|-------------:|---------------------------:|------------------------:|------------------------:|-------------------:|-----------------------:|
|     0.05 |       96.71 |        82.93 |                       6.87 |                   66.87 |                   41.84 |               2.39 |                  29.23 |
|     0.08 |       94.01 |        75.75 |                       6.18 |                   57.89 |                   48.17 |               2.08 |                  31.17 |
|     0.1  |       91.62 |        72.46 |                       5.98 |                   54.6  |                   50.09 |               2    |                  32.51 |
|     0.12 |       89.52 |        69.76 |                       5.72 |                   50.86 |                   52.09 |               1.92 |                  32.97 |
|     0.15 |       85.33 |        64.67 |                       5.42 |                   46.79 |                   54.3  |               1.84 |                  33.79 |
|     0.2  |       79.04 |        56.89 |                       4.65 |                   41.44 |                   56.42 |               1.77 |                  35.37 |
|     0.25 |       70.96 |        50    |                       4.66 |                   37.7  |                   55.61 |               1.8  |                  37.3  |
|     0.3  |       66.17 |        44.01 |                       4.53 |                   34.75 |                   56.48 |               1.77 |                  38.14 |

### Rojo + amarillo

|   umbral |   detecta_% |   a_tiempo_% |   antelacion_mediana_meses |   pacientes_con_aviso_% |   aciertan_los_avisos_% |   avisos_por_sonda |   fallecen_sin_sonda_% |
|---------:|------------:|-------------:|---------------------------:|------------------------:|------------------------:|-------------------:|-----------------------:|
|     0.05 |       97.31 |        84.13 |                       6.9  |                   71.89 |                   39.5  |               2.53 |                  29.97 |
|     0.08 |       95.21 |        80.54 |                       6.41 |                   67.15 |                   42.96 |               2.33 |                  32.63 |
|     0.1  |       94.01 |        77.84 |                       6.26 |                   65.25 |                   44.22 |               2.26 |                  33.59 |
|     0.12 |       93.71 |        77.25 |                       5.98 |                   63.75 |                   45.19 |               2.21 |                  34.16 |
|     0.15 |       91.02 |        74.25 |                       5.8  |                   61.41 |                   46.13 |               2.17 |                  35    |
|     0.2  |       87.72 |        70.36 |                       5.52 |                   59.34 |                   47.4  |               2.11 |                  36.01 |
|     0.25 |       85.63 |        67.07 |                       5.34 |                   58.17 |                   47.11 |               2.12 |                  36.73 |
|     0.3  |       83.53 |        64.07 |                       5.22 |                   56.94 |                   47.64 |               2.1  |                  37.17 |

## Cómo leerlo

- La relación de daños es un **supuesto clínico** (cuánto peor es llegar tarde que plantearla antes); los datos dicen qué umbral la cumple mejor, no cuál debe ser. Mejor si la fija el equipo clínico (IDIBELL).
- «Falsa alarma» incluye a quien fallece sin sonda (riesgo competitivo): avisar no le hace daño en sí, pero cuesta conversaciones y pruebas. Quien la necesita más tarde no cuenta como falsa alarma.
- El óptimo por paciente sale más bajo que la fórmula 1/(1+N) porque cada paciente tiene muchas visitas: con un umbral alto el aviso acaba llegando, pero tarde (FVC < 50 %). La fórmula decide visita a visita; aquí lo que cuenta es el primer aviso.
- Es una simulación retrospectiva con datos de ensayos: dice que la información estaba, no que el equipo habría actuado.

Tiempo: 77 s
