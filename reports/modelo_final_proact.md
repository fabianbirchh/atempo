# Modelo final Atempo · v8 · datos: PRO-ACT

Opciones del modelo: labs, l1_ratio · penalización 0.005 · pacientes de prueba: 1885.

## Discriminación y calibración (prueba)

| modelo                                   | evento   |   C-index |   AUC 6m |   Brier 6m |   IPA 6m |   Pendiente calib. 6m |
|:-----------------------------------------|:---------|----------:|---------:|-----------:|---------:|----------------------:|
| Línea base ΔFS + inicio bulbar           | N        |     0.773 |    0.79  |      0.084 |    0.086 |                 1.095 |
| Línea base ΔFS + inicio bulbar           | R        |     0.695 |    0.721 |      0.122 |    0.047 |                 1.295 |
| Lizio 2026 AF-PM (publicado)             | N        |     0.859 |    0.892 |      0.105 |   -0.148 |                 0.631 |
| Atempo (Cox por causa + LASSO, dinámico) | N        |     0.882 |    0.912 |      0.066 |    0.275 |                 1.148 |
| Atempo (Cox por causa + LASSO, dinámico) | R        |     0.787 |    0.824 |      0.111 |    0.135 |                 1.067 |

### Intervalos de confianza 95 % (bootstrap por paciente)

| metrica        |   valor |   IC95_inf |   IC95_sup |
|:---------------|--------:|-----------:|-----------:|
| main_c_N       |   0.882 |      0.868 |      0.894 |
| main_ipa_N     |   0.275 |      0.231 |      0.314 |
| main_calib_N   |   1.148 |      1.032 |      1.265 |
| main_c_R       |   0.787 |      0.769 |      0.808 |
| main_ipa_R     |   0.135 |      0.089 |      0.182 |
| main_calib_R   |   1.067 |      0.935 |      1.238 |
| baseline_c_N   |   0.773 |      0.752 |      0.797 |
| baseline_c_R   |   0.695 |      0.667 |      0.723 |
| lizio_c_N      |   0.859 |      0.842 |      0.875 |
| mainliz_c_N    |   0.882 |      0.867 |      0.894 |
| diff_base_c_N  |   0.11  |      0.09  |      0.129 |
| diff_base_c_R  |   0.092 |      0.067 |      0.127 |
| diff_lizio_c_N |   0.023 |      0.014 |      0.032 |

![Calibración](figures/final_calibracion_proact.png)

## Nivel de alerta: relación de daños (por defecto 4:1 → umbral 20%)

*Llegar tarde a la gastrostomía es N veces peor que plantearla antes de tiempo* → umbral = 1 / (1 + N).

### Sonda (gastrostomía) a 6 meses

|   relacion_danos |   umbral |   sensibilidad |   especificidad |   VPP |   VPN |   positivos_% |   beneficio_neto |
|-----------------:|---------:|---------------:|----------------:|------:|------:|--------------:|-----------------:|
|                2 |    0.333 |          0.444 |           0.955 | 0.529 | 0.938 |         8.557 |            0.025 |
|                3 |    0.25  |          0.565 |           0.927 | 0.469 | 0.949 |        12.258 |            0.036 |
|                4 |    0.2   |          0.647 |           0.901 | 0.428 | 0.956 |        15.392 |            0.044 |
|                6 |    0.143 |          0.751 |           0.853 | 0.368 | 0.967 |        20.779 |            0.055 |
|                9 |    0.1   |          0.857 |           0.791 | 0.319 | 0.979 |        27.349 |            0.066 |

### VNI a 6 meses

|   relacion_danos |   umbral |   sensibilidad |   especificidad |   VPP |   VPN |   positivos_% |   beneficio_neto |
|-----------------:|---------:|---------------:|----------------:|------:|------:|--------------:|-----------------:|
|                2 |    0.333 |          0.411 |           0.894 | 0.414 | 0.893 |        15.028 |            0.018 |
|                3 |    0.25  |          0.559 |           0.818 | 0.358 | 0.91  |        23.661 |            0.034 |
|                4 |    0.2   |          0.686 |           0.742 | 0.325 | 0.926 |        31.991 |            0.05  |
|                6 |    0.143 |          0.862 |           0.598 | 0.278 | 0.957 |        47.02  |            0.074 |
|                9 |    0.1   |          0.952 |           0.421 | 0.227 | 0.977 |        63.414 |            0.09  |

![Curva de decisión](figures/final_decision_proact.png)

## Equidad: ¿funciona igual en todos? (#30)

C-index, riesgo medio predicho frente a observado a 6 meses (Aalen-Johansen) y sensibilidad del nivel de alerta por subgrupo. Si un subgrupo va claramente peor, se dice en la app (nivel de confianza).

| subgrupo       |   pacientes |   C_N |   predicho_N_6m |   observado_N_6m |   C_R |   predicho_R_6m |   observado_R_6m |   sensibilidad_N |
|:---------------|------------:|------:|----------------:|-----------------:|------:|----------------:|-----------------:|-----------------:|
| Todos          |        1885 | 0.882 |           0.103 |            0.102 | 0.787 |           0.183 |            0.151 |            0.647 |
| Mujeres        |         704 | 0.873 |           0.127 |            0.123 | 0.776 |           0.183 |            0.164 |            0.703 |
| Hombres        |        1181 | 0.886 |           0.089 |            0.09  | 0.796 |           0.182 |            0.144 |            0.607 |
| < 65 años      |        1380 | 0.872 |           0.094 |            0.091 | 0.796 |           0.17  |            0.135 |            0.594 |
| ≥ 65 años      |         522 | 0.903 |           0.127 |            0.135 | 0.753 |           0.221 |            0.193 |            0.746 |
| Inicio bulbar  |         396 | 0.777 |           0.261 |            0.257 | 0.734 |           0.218 |            0.196 |            0.844 |
| Inicio espinal |        1393 | 0.894 |           0.062 |            0.063 | 0.804 |           0.17  |            0.14  |            0.448 |

## Qué ha aprendido el modelo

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
| R        | Edad                                        | 1.017 |         1.011 |         1.023 |       1.209 |
| R        | Sexo masculino                              | 1.478 |         1.287 |         1.696 |       1.207 |
| R        | Toma riluzol                                | 1.179 |         0.931 |         1.492 |       1.045 |
| R        | Meses desde el inicio de síntomas           | 0.992 |         0.984 |         1     |       0.917 |
| R        | Velocidad de progresión (ΔFS, puntos/mes)   | 1.38  |         1.103 |         1.727 |       1.137 |
| R        | Subescala motora fina                       | 1.027 |         1.003 |         1.051 |       1.093 |
| R        | Subescala motora gruesa                     | 0.96  |         0.937 |         0.984 |       0.878 |
| R        | Deglución (ítem 3)                          | 0.948 |         0.885 |         1.015 |       0.953 |
| R        | Disnea (ítem 10)                            | 0.784 |         0.74  |         0.831 |       0.821 |
| R        | Ortopnea (ítem 11)                          | 0.805 |         0.741 |         0.875 |       0.896 |
| R        | Pendiente del ALSFRS-R (puntos/mes)         | 0.963 |         0.913 |         1.017 |       0.967 |
| R        | FVC (% del teórico)                         | 0.982 |         0.979 |         0.986 |       0.714 |
| R        | Pendiente de la FVC (puntos/mes)            | 0.974 |         0.962 |         0.987 |       0.924 |
| R        | Peso perdido (%)                            | 1.019 |         1.005 |         1.034 |       1.074 |
| R        | IMC                                         | 1.028 |         1.01  |         1.047 |       1.104 |
| R        | Regiones afectadas (estadio King's)         | 1.246 |         1.148 |         1.352 |       1.184 |
| R        | Bicarbonato en sangre (mmol/L)              | 1.029 |         1.004 |         1.053 |       1.064 |
| R        | Cloro en sangre (mmol/L)                    | 0.931 |         0.909 |         0.953 |       0.846 |
| R        | Albúmina (g/L)                              | 0.987 |         0.968 |         1.007 |       0.963 |
| R        | Creatinina (µmol/L, refleja masa muscular)  | 0.986 |         0.982 |         0.991 |       0.799 |
| R        | Sin FVC reciente                            | 1.18  |         1.004 |         1.387 |       1.063 |

![Efectos](figures/final_efectos_hr_proact.png)

![Curvas de efecto](figures/final_curvas_proact.png)

