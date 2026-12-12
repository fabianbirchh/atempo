# Experimentos del modelo · datos: raw

Entrenamiento: 7536 pacientes · prueba: 1885 (partición por paciente). VC de 5 pliegues por paciente dentro del entrenamiento; rejilla de penalización [0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2]. Las decisiones se toman con la VC; la prueba se usa al final.

## Fase 1 · cada cambio frente a E0 (validación cruzada)

| nombre   |   c_N |   c_R |   ipa_N |   ipa_R |   c_mean |   c_mean_se |   n_vars |   pen_best |
|:---------|------:|------:|--------:|--------:|---------:|------------:|---------:|-----------:|
| E0       | 0.86  | 0.752 |   0.224 |   0.121 |    0.806 |       0.003 |     37.8 |      0.002 |
| E0+W     | 0.856 | 0.75  |   0.206 |   0.09  |    0.803 |       0.003 |     37.8 |      0.002 |
| E0+B     | 0.861 | 0.752 |   0.223 |   0.121 |    0.806 |       0.002 |     39.4 |      0.002 |
| E0+S     | 0.861 | 0.753 |   0.225 |   0.125 |    0.807 |       0.002 |     42.4 |      0.002 |
| E0+D     | 0.86  | 0.752 |   0.224 |   0.121 |    0.806 |       0.002 |     39.4 |      0.002 |
| E0+L     | 0.861 | 0.762 |   0.224 |   0.139 |    0.812 |       0.002 |     47.2 |      0.002 |
| E0+I     | 0.86  | 0.752 |   0.224 |   0.122 |    0.806 |       0.002 |     41.2 |      0.002 |

| cambio   | decision_docs15   | descripcion                                                  | se_queda   | motivo                                                                              |
|:---------|:------------------|:-------------------------------------------------------------|:-----------|:------------------------------------------------------------------------------------|
| W        | M2                | Cada paciente pesa lo mismo (1 / nº de visitas)              | False      | empeora ipa_N, ipa_R (ΔC N -0.004 · ΔC R -0.002 · ΔIPA N -0.018 · ΔIPA R -0.031)    |
| B        | M3                | Habla, salivación y deglución por separado                   | False      | no mejora lo suficiente (ΔC N +0.001 · ΔC R -0.000 · ΔIPA N -0.001 · ΔIPA R -0.000) |
| S        | M4                | Efectos curvos en FVC, ΔFS, edad y meses de evolución        | False      | no mejora lo suficiente (ΔC N +0.000 · ΔC R +0.001 · ΔIPA N +0.001 · ΔIPA R +0.004) |
| D        | M13               | Meses con disfagia y meses con FVC < 80 %                    | False      | no mejora lo suficiente (ΔC N +0.000 · ΔC R +0.000 · ΔIPA N -0.000 · ΔIPA R +0.000) |
| L        | M10               | Analíticas: bicarbonato, cloro, albúmina, creatinina         | True       | mejora (ΔC N +0.000 · ΔC R +0.010 · ΔIPA N +0.000 · ΔIPA R +0.018)                  |
| I        | M9                | Interacciones FVC × pendiente FVC, inicio bulbar × deglución | False      | no mejora lo suficiente (ΔC N -0.000 · ΔC R -0.000 · ΔIPA N +0.001 · ΔIPA R +0.001) |

## Modelo final: E0+L

Opciones: labs

### Prueba (una sola vez)

| modelo                                   | evento   |   C-index |   AUC 6m |   Brier 6m |   IPA 6m |   Pendiente calib. 6m |
|:-----------------------------------------|:---------|----------:|---------:|-----------:|---------:|----------------------:|
| Línea base ΔFS + inicio bulbar           | N        |     0.773 |    0.79  |      0.084 |    0.086 |                 1.095 |
| Línea base ΔFS + inicio bulbar           | R        |     0.695 |    0.721 |      0.122 |    0.047 |                 1.295 |
| Lizio 2026 AF-PM (publicado)             | N        |     0.859 |    0.892 |      0.105 |   -0.148 |                 0.631 |
| Atempo (Cox por causa + LASSO, dinámico) | N        |     0.882 |    0.912 |      0.067 |    0.271 |                 1.288 |
| Atempo (Cox por causa + LASSO, dinámico) | R        |     0.784 |    0.821 |      0.112 |    0.13  |                 1.139 |

### Intervalos de confianza 95 % (bootstrap por paciente)

| metrica        |   valor |   IC95_inf |   IC95_sup |
|:---------------|--------:|-----------:|-----------:|
| main_c_N       |   0.882 |      0.868 |      0.894 |
| main_ipa_N     |   0.271 |      0.233 |      0.306 |
| main_calib_N   |   1.288 |      1.159 |      1.418 |
| main_c_R       |   0.784 |      0.763 |      0.805 |
| main_ipa_R     |   0.13  |      0.084 |      0.171 |
| main_calib_R   |   1.139 |      0.981 |      1.322 |
| baseline_c_N   |   0.773 |      0.752 |      0.797 |
| baseline_c_R   |   0.695 |      0.667 |      0.723 |
| lizio_c_N      |   0.859 |      0.842 |      0.875 |
| mainliz_c_N    |   0.882 |      0.867 |      0.894 |
| diff_base_c_N  |   0.11  |      0.09  |      0.128 |
| diff_base_c_R  |   0.088 |      0.064 |      0.123 |
| diff_lizio_c_N |   0.023 |      0.014 |      0.032 |

### Primera visita de cada paciente

{"main_N_c": 0.8724953390854078, "lizio_N_c": 0.8505639009487559, "baseline_N_c": 0.7959494948869302}

### Nivel de alerta en el umbral (elegido en entrenamiento)

|    |   umbral |   sensibilidad |   especificidad |   VPP |   VPN |   positivos_% |   beneficio_neto |
|:---|---------:|---------------:|----------------:|------:|------:|--------------:|-----------------:|
| N  |      0.2 |          0.631 |           0.903 | 0.427 | 0.955 |        15.041 |            0.043 |
| R  |      0.2 |          0.689 |           0.739 | 0.323 | 0.926 |        32.257 |            0.05  |

### Comprobación de signos clínicos

| evento   | variable                                    | esperado   | obtenido   |    HR | ok   |
|:---------|:--------------------------------------------|:-----------|:-----------|------:|:-----|
| N        | Inicio bulbar                               | +          | +          | 1.522 | ✅   |
| N        | Velocidad de progresión (ΔFS, puntos/mes)   | +          | +          | 1.286 | ✅   |
| N        | Subescala bulbar (habla, saliva, deglución) | -          | -          | 0.837 | ✅   |
| N        | Deglución (ítem 3)                          | -          | -          | 0.598 | ✅   |
| N        | Peso perdido (%)                            | +          | +          | 1.03  | ✅   |
| N        | IMC                                         | -          | -          | 0.973 | ✅   |
| R        | Velocidad de progresión (ΔFS, puntos/mes)   | +          | +          | 1.375 | ✅   |
| R        | Disnea (ítem 10)                            | -          | -          | 0.782 | ✅   |
| R        | Ortopnea (ítem 11)                          | -          | -          | 0.802 | ✅   |
| R        | FVC (% del teórico)                         | -          | -          | 0.982 | ✅   |
| R        | Pendiente de la FVC (puntos/mes)            | -          | -          | 0.973 | ✅   |
| R        | Bicarbonato en sangre (mmol/L)              | +          | +          | 1.021 | ✅   |
| R        | Cloro en sangre (mmol/L)                    | -          | -          | 0.937 | ✅   |

### Variables del modelo final

| evento   | descripcion                                 |    HR |   HR_IC95_inf |   HR_IC95_sup |   HR_por_DE |
|:---------|:--------------------------------------------|------:|--------------:|--------------:|------------:|
| N        | Edad                                        | 1.013 |         1.008 |         1.019 |       1.162 |
| N        | Inicio bulbar                               | 1.522 |         1.317 |         1.758 |       1.167 |
| N        | Toma riluzol                                | 1.166 |         0.981 |         1.386 |       1.056 |
| N        | Meses desde el inicio de síntomas           | 0.984 |         0.979 |         0.99  |       0.813 |
| N        | Velocidad de progresión (ΔFS, puntos/mes)   | 1.286 |         1.108 |         1.493 |       1.116 |
| N        | Subescala bulbar (habla, saliva, deglución) | 0.837 |         0.814 |         0.86  |       0.657 |
| N        | Deglución (ítem 3)                          | 0.598 |         0.551 |         0.648 |       0.69  |
| N        | FVC (% del teórico)                         | 0.991 |         0.988 |         0.995 |       0.834 |
| N        | Pendiente de la FVC (puntos/mes)            | 0.986 |         0.975 |         0.997 |       0.955 |
| N        | FVC mínima hasta ahora                      | 0.995 |         0.992 |         0.999 |       0.905 |
| N        | Peso perdido (%)                            | 1.03  |         1.016 |         1.044 |       1.14  |
| N        | Pendiente del peso (kg/mes)                 | 0.901 |         0.858 |         0.946 |       0.917 |
| N        | IMC                                         | 0.973 |         0.957 |         0.988 |       0.902 |
| N        | Regiones afectadas (estadio King's)         | 1.127 |         1.046 |         1.214 |       1.096 |
| N        | Escala antigua (sin ítems 10-12 separados)  | 0.59  |         0.515 |         0.676 |       0.775 |
| N        | Cloro en sangre (mmol/L)                    | 0.979 |         0.963 |         0.995 |       0.942 |
| N        | Creatinina (µmol/L, refleja masa muscular)  | 0.994 |         0.991 |         0.998 |       0.903 |
| R        | Edad                                        | 1.019 |         1.013 |         1.025 |       1.228 |
| R        | Sexo masculino                              | 1.472 |         1.281 |         1.691 |       1.204 |
| R        | Meses desde el inicio de síntomas           | 0.992 |         0.984 |         1     |       0.918 |
| R        | Velocidad de progresión (ΔFS, puntos/mes)   | 1.375 |         1.098 |         1.723 |       1.135 |
| R        | Subescala motora fina                       | 1.027 |         1.003 |         1.052 |       1.093 |
| R        | Subescala motora gruesa                     | 0.96  |         0.937 |         0.984 |       0.877 |
| R        | Deglución (ítem 3)                          | 0.946 |         0.884 |         1.014 |       0.952 |
| R        | Disnea (ítem 10)                            | 0.782 |         0.738 |         0.829 |       0.819 |
| R        | Ortopnea (ítem 11)                          | 0.802 |         0.738 |         0.872 |       0.895 |
| R        | Pendiente del ALSFRS-R (puntos/mes)         | 0.966 |         0.914 |         1.021 |       0.969 |
| R        | FVC (% del teórico)                         | 0.982 |         0.979 |         0.986 |       0.712 |
| R        | Pendiente de la FVC (puntos/mes)            | 0.973 |         0.96  |         0.986 |       0.92  |
| R        | Peso perdido (%)                            | 1.011 |         0.994 |         1.028 |       1.042 |
| R        | Pendiente del peso (kg/mes)                 | 0.961 |         0.907 |         1.019 |       0.972 |
| R        | IMC                                         | 1.027 |         1.009 |         1.045 |       1.099 |
| R        | Regiones afectadas (estadio King's)         | 1.241 |         1.144 |         1.348 |       1.181 |
| R        | Bicarbonato en sangre (mmol/L)              | 1.021 |         0.998 |         1.045 |       1.047 |
| R        | Cloro en sangre (mmol/L)                    | 0.937 |         0.916 |         0.958 |       0.859 |
| R        | Creatinina (µmol/L, refleja masa muscular)  | 0.986 |         0.982 |         0.99  |       0.799 |
| R        | Sin FVC reciente                            | 1.339 |         1.133 |         1.581 |       1.114 |
| R        | Sin analítica reciente                      | 0.773 |         0.679 |         0.88  |       0.88  |

## Sensibilidades (mismo modelo, otras definiciones de eventos)

| analisis                                              |   eventos_N |   c_N |   c_N_base |   ipa_N |   eventos_R |   c_R |   c_R_base |   ipa_R |
|:------------------------------------------------------|------------:|------:|-----------:|--------:|------------:|------:|-----------:|--------:|
| Principal: R = ítem 12 ≤ 3, con confirmación          |        1838 | 0.882 |      0.773 |   0.271 |        1512 | 0.784 |      0.695 |    0.13 |
| R = ítem 12 ≤ 3 o FVC < 50 % (incluye escala antigua) |        1838 | 0.882 |      0.773 |   0.271 |        3360 | 0.829 |      0.713 |    0.32 |
| Sin regla de confirmación de eventos                  |        1869 | 0.873 |      0.764 |   0.275 |        1518 | 0.779 |      0.694 |    0.13 |

## Registro: todas las variantes en prueba (no se usó para decidir)

| nombre   |   c_N |   c_R |   ipa_N |   ipa_R |   calib_N |   calib_R |   n_vars |
|:---------|------:|------:|--------:|--------:|----------:|----------:|---------:|
| E0       | 0.882 | 0.779 |   0.27  |   0.137 |     1.275 |     1.234 |       38 |
| E0+W     | 0.875 | 0.771 |   0.257 |   0.063 |     1.215 |     1.221 |       38 |
| E0+B     | 0.881 | 0.779 |   0.267 |   0.136 |     1.258 |     1.231 |       41 |
| E0+S     | 0.881 | 0.778 |   0.269 |   0.143 |     1.265 |     1.251 |       43 |
| E0+D     | 0.881 | 0.779 |   0.267 |   0.137 |     1.269 |     1.243 |       40 |
| E0+L     | 0.883 | 0.784 |   0.271 |   0.135 |     1.278 |     1.153 |       50 |
| E0+I     | 0.882 | 0.779 |   0.271 |   0.14  |     1.281 |     1.245 |       41 |

Tiempo total: 310 s · modelo guardado como v5 (local, no se sube).
