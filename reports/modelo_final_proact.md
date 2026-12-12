# Modelo final Atempo · v6 · datos: PRO-ACT

Opciones del modelo: labs · penalización 0.005 · pacientes de prueba: 1885.

## Discriminación y calibración (prueba)

| modelo                                   | evento   |   C-index |   AUC 6m |   Brier 6m |   IPA 6m |   Pendiente calib. 6m |
|:-----------------------------------------|:---------|----------:|---------:|-----------:|---------:|----------------------:|
| Línea base ΔFS + inicio bulbar           | N        |     0.773 |    0.79  |      0.084 |    0.086 |                 1.095 |
| Línea base ΔFS + inicio bulbar           | R        |     0.695 |    0.721 |      0.122 |    0.047 |                 1.295 |
| Lizio 2026 AF-PM (publicado)             | N        |     0.859 |    0.892 |      0.105 |   -0.148 |                 0.631 |
| Atempo (Cox por causa + LASSO, dinámico) | N        |     0.882 |    0.912 |      0.066 |    0.276 |                 1.138 |
| Atempo (Cox por causa + LASSO, dinámico) | R        |     0.785 |    0.821 |      0.111 |    0.133 |                 1.178 |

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
|                2 |    0.333 |          0.499 |           0.943 | 0.502 | 0.943 |        10.128 |            0.026 |
|                3 |    0.25  |          0.608 |           0.911 | 0.439 | 0.953 |        14.094 |            0.036 |
|                4 |    0.2   |          0.692 |           0.883 | 0.404 | 0.961 |        17.422 |            0.044 |
|                6 |    0.143 |          0.796 |           0.829 | 0.347 | 0.972 |        23.347 |            0.056 |
|                9 |    0.1   |          0.894 |           0.763 | 0.301 | 0.983 |        30.268 |            0.067 |

### VNI a 6 meses

|   relacion_danos |   umbral |   sensibilidad |   especificidad |   VPP |   VPN |   positivos_% |   beneficio_neto |
|-----------------:|---------:|---------------:|----------------:|------:|------:|--------------:|-----------------:|
|                2 |    0.333 |          0.375 |           0.903 | 0.413 | 0.888 |        13.735 |            0.016 |
|                3 |    0.25  |          0.545 |           0.825 | 0.36  | 0.908 |        22.899 |            0.034 |
|                4 |    0.2   |          0.682 |           0.737 | 0.319 | 0.926 |        32.39  |            0.048 |
|                6 |    0.143 |          0.876 |           0.572 | 0.268 | 0.961 |        49.474 |            0.072 |
|                9 |    0.1   |          0.964 |           0.378 | 0.217 | 0.982 |        67.38  |            0.087 |

![Curva de decisión](figures/final_decision_proact.png)

## Equidad: ¿funciona igual en todos? (#30)

C-index, riesgo medio predicho frente a observado a 6 meses (Aalen-Johansen) y sensibilidad del semáforo por subgrupo. Si un subgrupo va claramente peor, se dice en la app (nivel de confianza).

| subgrupo       |   pacientes |   C_N |   predicho_N_6m |   observado_N_6m |   C_R |   predicho_R_6m |   observado_R_6m |   sensibilidad_N |
|:---------------|------------:|------:|----------------:|-----------------:|------:|----------------:|-----------------:|-----------------:|
| Todos          |        1885 | 0.882 |           0.115 |            0.102 | 0.785 |           0.182 |            0.151 |            0.692 |
| Mujeres        |         704 | 0.873 |           0.142 |            0.123 | 0.775 |           0.183 |            0.164 |            0.748 |
| Hombres        |        1181 | 0.887 |           0.1   |            0.09  | 0.792 |           0.182 |            0.144 |            0.65  |
| < 65 años      |        1380 | 0.872 |           0.106 |            0.091 | 0.793 |           0.171 |            0.135 |            0.64  |
| ≥ 65 años      |         522 | 0.903 |           0.141 |            0.135 | 0.751 |           0.217 |            0.193 |            0.787 |
| Inicio bulbar  |         396 | 0.777 |           0.288 |            0.257 | 0.732 |           0.214 |            0.196 |            0.876 |
| Inicio espinal |        1393 | 0.894 |           0.071 |            0.063 | 0.802 |           0.17  |            0.14  |            0.509 |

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
| R        | Edad                                        | 1.018 |         1.012 |         1.024 |       1.22  |
| R        | Sexo masculino                              | 1.474 |         1.284 |         1.693 |       1.205 |
| R        | Meses desde el inicio de síntomas           | 0.992 |         0.984 |         0.999 |       0.914 |
| R        | Velocidad de progresión (ΔFS, puntos/mes)   | 1.379 |         1.102 |         1.726 |       1.136 |
| R        | Subescala motora fina                       | 1.025 |         1.002 |         1.05  |       1.088 |
| R        | Subescala motora gruesa                     | 0.958 |         0.935 |         0.982 |       0.873 |
| R        | Deglución (ítem 3)                          | 0.945 |         0.882 |         1.012 |       0.95  |
| R        | Disnea (ítem 10)                            | 0.785 |         0.741 |         0.831 |       0.822 |
| R        | Ortopnea (ítem 11)                          | 0.804 |         0.74  |         0.873 |       0.895 |
| R        | Pendiente del ALSFRS-R (puntos/mes)         | 0.966 |         0.915 |         1.02  |       0.969 |
| R        | FVC (% del teórico)                         | 0.982 |         0.979 |         0.986 |       0.716 |
| R        | Pendiente de la FVC (puntos/mes)            | 0.974 |         0.962 |         0.987 |       0.923 |
| R        | Peso perdido (%)                            | 1.017 |         1.003 |         1.032 |       1.066 |
| R        | IMC                                         | 1.028 |         1.01  |         1.045 |       1.101 |
| R        | Regiones afectadas (estadio King's)         | 1.242 |         1.145 |         1.348 |       1.181 |
| R        | Bicarbonato en sangre (mmol/L)              | 1.028 |         1.004 |         1.053 |       1.063 |
| R        | Cloro en sangre (mmol/L)                    | 0.932 |         0.91  |         0.954 |       0.849 |
| R        | Creatinina (µmol/L, refleja masa muscular)  | 0.986 |         0.982 |         0.99  |       0.796 |
| R        | Sin FVC reciente                            | 1.187 |         1.01  |         1.396 |       1.066 |
| R        | Sin peso reciente                           | 0.88  |         0.749 |         1.033 |       0.949 |

![Efectos](figures/final_efectos_hr_proact.png)

![Curvas de efecto](figures/final_curvas_proact.png)

