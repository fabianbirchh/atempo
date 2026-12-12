# Resultados Atempo · datos: synthetic

Pacientes de entrenamiento: 2400 · de prueba: 600 (partición por paciente). Eventos en prueba: N = 239, R = 270.

## Comparativa (todas las visitas de los pacientes de prueba)

| modelo                                    | evento   |   C-index |   AUC 6m |   Brier 6m |   IPA 6m |   Pendiente calib. 6m |
|:------------------------------------------|:---------|----------:|---------:|-----------:|---------:|----------------------:|
| Línea base ΔFS + inicio bulbar            | N        |     0.91  |    0.923 |      0.048 |    0.326 |                 1.169 |
| Línea base ΔFS + inicio bulbar            | R        |     0.668 |    0.685 |      0.079 |   -0.001 |                 0.72  |
| Lizio 2026 AF-PM (publicado)              | N        |     0.899 |    0.921 |      0.073 |   -0.02  |                 0.902 |
| Atempo (Cox por causa + LASSO, dinámico) | N        |     0.965 |    0.981 |      0.029 |    0.597 |                 1.414 |
| Atempo (Cox por causa + LASSO, dinámico) | R        |     0.893 |    0.925 |      0.069 |    0.123 |                 1.031 |

## Solo la primera visita (comparación justa con un modelo "de una vez")

- C-index N · Atempo: 0.975 · Lizio: 0.921 · línea base: 0.928

## Nivel de alerta (umbral elegido en entrenamiento para sensibilidad ≥ 85%, medido en prueba)

|    |   umbral |   sensibilidad |   especificidad |   VPP |   VPN |   positivos_% |
|:---|---------:|---------------:|----------------:|------:|------:|--------------:|
| N  |     0.2  |          0.819 |           0.967 | 0.645 | 0.989 |         9.797 |
| R  |     0.14 |          0.854 |           0.858 | 0.367 | 0.982 |        20.146 |

## Variables elegidas por LASSO (hazard ratio e IC 95 %)

| evento   | descripcion                                 |    HR |   HR_IC95_inf |   HR_IC95_sup |   HR_por_DE |
|:---------|:--------------------------------------------|------:|--------------:|--------------:|------------:|
| N        | Inicio bulbar                               | 2.015 |         1.564 |         2.598 |       1.274 |
| N        | Subescala bulbar (habla, saliva, deglución) | 0.423 |         0.403 |         0.444 |       0.19  |
| R        | Velocidad de progresión (ΔFS, puntos/mes)   | 6.121 |         3.452 |        10.854 |       1.6   |
| R        | FVC (% del teórico)                         | 0.967 |         0.962 |         0.972 |       0.576 |
| R        | FVC mínima hasta ahora                      | 0.979 |         0.973 |         0.985 |       0.715 |
