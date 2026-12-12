# Experimentos del modelo · datos: synthetic

Entrenamiento: 2400 pacientes · prueba: 600 (partición por paciente). VC de 3 pliegues por paciente dentro del entrenamiento; rejilla de penalización [0.005, 0.05]. Las decisiones se toman con la VC; la prueba se usa al final.

## Fase 1 · cada cambio frente a E0 (validación cruzada)

| nombre   |   c_N |   c_R |   ipa_N |   ipa_R |   c_mean |   c_mean_se |   n_vars |   pen_best |
|:---------|------:|------:|--------:|--------:|---------:|------------:|---------:|-----------:|
| E0       | 0.956 | 0.905 |   0.533 |   0.228 |    0.931 |       0.001 |    5.333 |      0.05  |
| E0+W     | 0.956 | 0.905 |   0.521 |   0.25  |    0.931 |       0     |    5.333 |      0.05  |
| E0+B     | 0.958 | 0.905 |   0.535 |   0.228 |    0.931 |       0.001 |    7.333 |      0.05  |
| E0+S     | 0.964 | 0.896 |   0.574 |   0.282 |    0.93  |       0.003 |   32.667 |      0.005 |
| E0+D     | 0.956 | 0.905 |   0.533 |   0.228 |    0.931 |       0.001 |    5.333 |      0.05  |
| E0+L     | 0.956 | 0.905 |   0.533 |   0.228 |    0.931 |       0.001 |    5.333 |      0.05  |
| E0+I     | 0.957 | 0.905 |   0.545 |   0.228 |    0.931 |       0.001 |   14.667 |      0.05  |

| cambio   | decision_docs15   | descripcion                                                  | se_queda   | motivo                                                                              |
|:---------|:------------------|:-------------------------------------------------------------|:-----------|:------------------------------------------------------------------------------------|
| W        | M2                | Cada paciente pesa lo mismo (1 / nº de visitas)              | False      | empeora ipa_N (ΔC N -0.000 · ΔC R +0.001 · ΔIPA N -0.012 · ΔIPA R +0.022)           |
| B        | M3                | Habla, salivación y deglución por separado                   | False      | no mejora lo suficiente (ΔC N +0.001 · ΔC R +0.000 · ΔIPA N +0.003 · ΔIPA R +0.000) |
| S        | M4                | Efectos curvos en FVC, ΔFS, edad y meses de evolución        | False      | empeora c_R (ΔC N +0.008 · ΔC R -0.009 · ΔIPA N +0.041 · ΔIPA R +0.055)             |
| D        | M13               | Meses con disfagia y meses con FVC < 80 %                    | False      | no mejora lo suficiente (ΔC N +0.000 · ΔC R +0.000 · ΔIPA N +0.000 · ΔIPA R +0.000) |
| L        | M10               | Analíticas: bicarbonato, cloro, albúmina, creatinina         | False      | no mejora lo suficiente (ΔC N +0.000 · ΔC R +0.000 · ΔIPA N +0.000 · ΔIPA R +0.000) |
| I        | M9                | Interacciones FVC × pendiente FVC, inicio bulbar × deglución | True       | mejora (ΔC N +0.001 · ΔC R +0.000 · ΔIPA N +0.012 · ΔIPA R +0.000)                  |

## Modelo final: E0+I

Opciones: interactions

### Prueba (una sola vez)

| modelo                                    | evento   |   C-index |   AUC 6m |   Brier 6m |   IPA 6m |   Pendiente calib. 6m |
|:------------------------------------------|:---------|----------:|---------:|-----------:|---------:|----------------------:|
| Línea base ΔFS + inicio bulbar            | N        |     0.93  |    0.943 |      0.044 |    0.357 |                 1.269 |
| Línea base ΔFS + inicio bulbar            | R        |     0.668 |    0.685 |      0.079 |   -0.001 |                 0.72  |
| Lizio 2026 AF-PM (publicado)              | N        |     0.909 |    0.929 |      0.071 |   -0.024 |                 0.962 |
| Atempo (Cox por causa + LASSO, dinámico) | N        |     0.966 |    0.981 |      0.027 |    0.604 |                 1.436 |
| Atempo (Cox por causa + LASSO, dinámico) | R        |     0.893 |    0.925 |      0.069 |    0.123 |                 1.031 |

### Intervalos de confianza 95 % (bootstrap por paciente)

| metrica        |   valor |   IC95_inf |   IC95_sup |
|:---------------|--------:|-----------:|-----------:|
| main_c_N       |   0.966 |      0.954 |      0.972 |
| main_ipa_N     |   0.604 |      0.459 |      0.658 |
| main_calib_N   |   1.436 |      1.192 |      1.594 |
| main_c_R       |   0.893 |      0.867 |      0.905 |
| main_ipa_R     |   0.123 |     -0.066 |      0.22  |
| main_calib_R   |   1.031 |      0.695 |      1.483 |
| baseline_c_N   |   0.93  |      0.915 |      0.951 |
| baseline_c_R   |   0.668 |      0.621 |      0.719 |
| lizio_c_N      |   0.909 |      0.875 |      0.922 |
| diff_base_c_N  |   0.036 |      0.014 |      0.048 |
| diff_base_c_R  |   0.226 |      0.176 |      0.256 |
| diff_lizio_c_N |   0.057 |      0.045 |      0.083 |

### Primera visita de cada paciente

{"main_N_c": 0.9731649069884364, "lizio_N_c": 0.9252136752136753, "baseline_N_c": 0.9385055304172951}

### Nivel de alerta en el umbral (elegido en entrenamiento)

|    |   umbral |   sensibilidad |   especificidad |   VPP |   VPN |   positivos_% |
|:---|---------:|---------------:|----------------:|------:|------:|--------------:|
| N  |     0.2  |          0.852 |           0.955 | 0.588 | 0.991 |        10.804 |
| R  |     0.14 |          0.854 |           0.858 | 0.367 | 0.982 |        20.146 |

### Comprobación de signos clínicos

| evento   | variable                                    | esperado   | obtenido   |    HR | ok   |
|:---------|:--------------------------------------------|:-----------|:-----------|------:|:-----|
| N        | Inicio bulbar                               | +          | +          | 2.091 | ✅   |
| N        | Subescala bulbar (habla, saliva, deglución) | -          | -          | 0.475 | ✅   |
| N        | Deglución (ítem 3)                          | -          | -          | 0.603 | ✅   |
| R        | Velocidad de progresión (ΔFS, puntos/mes)   | +          | +          | 6.121 | ✅   |
| R        | FVC (% del teórico)                         | -          | -          | 0.967 | ✅   |
| R        | FVC mínima hasta ahora                      | -          | -          | 0.979 | ✅   |

### Variables del modelo final

| evento   | descripcion                                 |    HR |   HR_IC95_inf |   HR_IC95_sup |   HR_por_DE |
|:---------|:--------------------------------------------|------:|--------------:|--------------:|------------:|
| N        | Inicio bulbar                               | 2.091 |         1.51  |         2.895 |       1.298 |
| N        | Subescala bulbar (habla, saliva, deglución) | 0.475 |         0.454 |         0.497 |       0.225 |
| N        | Deglución (ítem 3)                          | 0.603 |         0.53  |         0.688 |       0.697 |
| N        | Inicio bulbar × Deglución (ítem 3)          | 1.13  |         0.898 |         1.422 |       1.041 |
| R        | Velocidad de progresión (ΔFS, puntos/mes)   | 6.121 |         3.452 |        10.854 |       1.6   |
| R        | FVC (% del teórico)                         | 0.967 |         0.962 |         0.972 |       0.576 |
| R        | FVC mínima hasta ahora                      | 0.979 |         0.973 |         0.985 |       0.715 |

## Sensibilidades (mismo modelo, otras definiciones de eventos)

| analisis                                              |   eventos_N |   c_N |   c_N_base |   ipa_N |   eventos_R |   c_R |   c_R_base |   ipa_R |
|:------------------------------------------------------|------------:|------:|-----------:|--------:|------------:|------:|-----------:|--------:|
| Principal: R = ítem 12 ≤ 3, con confirmación          |         225 | 0.966 |       0.93 |   0.604 |         270 | 0.893 |      0.668 |   0.123 |
| R = ítem 12 ≤ 3 o FVC < 50 % (incluye escala antigua) |         225 | 0.966 |       0.93 |   0.604 |         437 | 0.924 |      0.701 |   0.533 |
| Sin regla de confirmación de eventos                  |         239 | 0.965 |       0.91 |   0.594 |         270 | 0.893 |      0.668 |   0.123 |

## Registro: todas las variantes en prueba (no se usó para decidir)

| nombre   |   c_N |   c_R |   ipa_N |   ipa_R |   calib_N |   calib_R |   n_vars |
|:---------|------:|------:|--------:|--------:|----------:|----------:|---------:|
| E0       | 0.966 | 0.893 |   0.609 |   0.123 |     1.504 |     1.031 |        5 |
| E0+W     | 0.966 | 0.894 |   0.616 |   0.127 |     1.385 |     0.961 |        5 |
| E0+B     | 0.967 | 0.893 |   0.612 |   0.123 |     1.427 |     1.031 |        7 |
| E0+S     | 0.973 | 0.886 |   0.648 |   0.187 |     1.623 |     1.104 |       38 |
| E0+D     | 0.966 | 0.893 |   0.609 |   0.123 |     1.504 |     1.031 |        5 |
| E0+L     | 0.966 | 0.893 |   0.609 |   0.123 |     1.504 |     1.031 |        5 |
| E0+I     | 0.966 | 0.893 |   0.604 |   0.123 |     1.436 |     1.031 |        7 |

Tiempo total: 65 s · modelo guardado como v3 (local, no se sube).
