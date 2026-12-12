# Modelo final Atempo · v5 · datos: PRO-ACT

Opciones del modelo: labs · penalización 0.005 · pacientes de prueba: 1885.

## Discriminación y calibración (prueba)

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

![Calibración](figures/final_calibracion_proact.png)

## Semáforo: relación de daños (por defecto 4:1 → umbral 20%)

*Llegar tarde a la gastrostomía es N veces peor que plantearla antes de tiempo* → umbral = 1 / (1 + N).

### Sonda (gastrostomía) a 6 meses

|   relacion_danos |   umbral |   sensibilidad |   especificidad |   VPP |   VPN |   positivos_% |   beneficio_neto |
|-----------------:|---------:|---------------:|----------------:|------:|------:|--------------:|-----------------:|
|                2 |    0.333 |          0.416 |           0.961 | 0.549 | 0.935 |         7.703 |            0.025 |
|                3 |    0.25  |          0.545 |           0.932 | 0.477 | 0.947 |        11.648 |            0.035 |
|                4 |    0.2   |          0.631 |           0.903 | 0.427 | 0.955 |        15.041 |            0.043 |
|                6 |    0.143 |          0.755 |           0.851 | 0.366 | 0.967 |        20.987 |            0.055 |
|                9 |    0.1   |          0.875 |           0.779 | 0.311 | 0.981 |        28.662 |            0.067 |

### VNI a 6 meses

|   relacion_danos |   umbral |   sensibilidad |   especificidad |   VPP |   VPN |   positivos_% |   beneficio_neto |
|-----------------:|---------:|---------------:|----------------:|------:|------:|--------------:|-----------------:|
|                2 |    0.333 |          0.383 |           0.9   | 0.412 | 0.889 |        14.097 |            0.017 |
|                3 |    0.25  |          0.554 |           0.822 | 0.36  | 0.909 |        23.322 |            0.034 |
|                4 |    0.2   |          0.689 |           0.739 | 0.323 | 0.926 |        32.257 |            0.05  |
|                6 |    0.143 |          0.873 |           0.568 | 0.266 | 0.958 |        49.692 |            0.071 |
|                9 |    0.1   |          0.971 |           0.377 | 0.218 | 0.983 |        67.465 |            0.089 |

![Curva de decisión](figures/final_decision_proact.png)

## Equidad: ¿funciona igual en todos? (#30)

C-index, riesgo medio predicho frente a observado a 6 meses (Aalen-Johansen) y sensibilidad del semáforo por subgrupo. Si un subgrupo va claramente peor, se dice en la app (nivel de confianza).

| subgrupo       |   pacientes |   C_N |   predicho_N_6m |   observado_N_6m |   C_R |   predicho_R_6m |   observado_R_6m |   sensibilidad_N |
|:---------------|------------:|------:|----------------:|-----------------:|------:|----------------:|-----------------:|-----------------:|
| Todos          |        1885 | 0.882 |           0.102 |            0.102 | 0.784 |           0.185 |            0.151 |            0.631 |
| Mujeres        |         704 | 0.873 |           0.125 |            0.123 | 0.768 |           0.184 |            0.164 |            0.688 |
| Hombres        |        1181 | 0.887 |           0.09  |            0.09  | 0.795 |           0.185 |            0.144 |            0.59  |
| < 65 años      |        1380 | 0.872 |           0.095 |            0.091 | 0.791 |           0.172 |            0.135 |            0.581 |
| ≥ 65 años      |         522 | 0.903 |           0.124 |            0.135 | 0.752 |           0.222 |            0.193 |            0.723 |
| Inicio bulbar  |         396 | 0.777 |           0.248 |            0.257 | 0.735 |           0.215 |            0.196 |            0.826 |
| Inicio espinal |        1393 | 0.894 |           0.065 |            0.063 | 0.8   |           0.171 |            0.14  |            0.432 |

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

![Efectos](figures/final_efectos_hr_proact.png)

![Curvas de efecto](figures/final_curvas_proact.png)

