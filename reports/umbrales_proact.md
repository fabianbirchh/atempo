# ¿Dónde poner los umbrales? · sonda y VNI a 6 meses

Umbrales elegidos con predicciones **fuera de pliegue del entrenamiento**; las cifras de la tabla son de la **prueba** (pacientes no vistos).

**Fórmula de la relación de daños.** Avisar compensa si `p × beneficio ≥ (1 − p) × daño`, es decir, si `p ≥ 1 / (1 + beneficio/daño)`. Si llegar tarde es N veces peor que actuar antes de tiempo, el umbral es `1 / (1 + N)`: 4:1 → 20 %, 9:1 → 10 %.

## Sonda (gastrostomía)

| regla               |   umbral |   sensibilidad |   especificidad |   visitas_con_aviso_% |   aciertan_los_avisos_% |   avisos_por_caso |   beneficio_neto |
|:--------------------|---------:|---------------:|----------------:|----------------------:|------------------------:|------------------:|-----------------:|
| Daños 2:1           |    0.333 |             44 |              95 |                 8.557 |                  52.85  |             1.892 |            0.025 |
| Daños 3:1           |    0.25  |             56 |              93 |                12.258 |                  46.912 |             2.132 |            0.036 |
| Daños 4:1           |    0.2   |             65 |              90 |                15.392 |                  42.816 |             2.336 |            0.044 |
| Daños 6:1           |    0.143 |             75 |              85 |                20.779 |                  36.791 |             2.718 |            0.054 |
| Daños 9:1           |    0.1   |             86 |              79 |                27.349 |                  31.882 |             3.137 |            0.066 |
| Youden (equilibrio) |    0.095 |             87 |              78 |                28.382 |                  31.197 |             3.205 |            0.068 |
| Sensibilidad ≥ 90 % |    0.06  |             97 |              68 |                38.309 |                  25.648 |             3.899 |            0.08  |

Rango útil (beneficio neto mayor que avisar a todos o a nadie, en entrenamiento): 2% a 56%.

## VNI

| regla               |   umbral |   sensibilidad |   especificidad |   visitas_con_aviso_% |   aciertan_los_avisos_% |   avisos_por_caso |   beneficio_neto |
|:--------------------|---------:|---------------:|----------------:|----------------------:|------------------------:|------------------:|-----------------:|
| Daños 2:1           |    0.333 |             41 |              89 |                15.028 |                  41.369 |             2.417 |            0.017 |
| Daños 3:1           |    0.25  |             56 |              82 |                23.661 |                  35.777 |             2.795 |            0.033 |
| Daños 4:1           |    0.2   |             69 |              74 |                31.991 |                  32.454 |             3.081 |            0.049 |
| Daños 6:1           |    0.143 |             86 |              60 |                47.02  |                  27.766 |             3.602 |            0.074 |
| Daños 9:1           |    0.1   |             95 |              42 |                63.414 |                  22.731 |             4.399 |            0.09  |
| Youden (equilibrio) |    0.155 |             82 |              63 |                43.344 |                  28.772 |             3.476 |            0.068 |
| Sensibilidad ≥ 90 % |    0.1   |             95 |              42 |                63.414 |                  22.731 |             4.399 |            0.09  |

Rango útil (beneficio neto mayor que avisar a todos o a nadie, en entrenamiento): 2% a 48%.
