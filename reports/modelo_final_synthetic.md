# Modelo final Atempo · v3 · datos: synthetic

Opciones del modelo: interactions · penalización 0.05 · pacientes de prueba: 600.

## Discriminación y calibración (prueba)

| modelo                                   | evento   |   C-index |   AUC 6m |   Brier 6m |   IPA 6m |   Pendiente calib. 6m |
|:-----------------------------------------|:---------|----------:|---------:|-----------:|---------:|----------------------:|
| Línea base ΔFS + inicio bulbar           | N        |     0.93  |    0.943 |      0.044 |    0.357 |                 1.269 |
| Línea base ΔFS + inicio bulbar           | R        |     0.668 |    0.685 |      0.079 |   -0.001 |                 0.72  |
| Lizio 2026 AF-PM (publicado)             | N        |     0.909 |    0.929 |      0.071 |   -0.024 |                 0.962 |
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

![Calibración](figures/final_calibracion_synthetic.png)

## Nivel de alerta: relación de daños (por defecto 4:1 → umbral 20%)

*Llegar tarde a la gastrostomía es N veces peor que plantearla antes de tiempo* → umbral = 1 / (1 + N).

### Sonda (gastrostomía) a 6 meses

|   relacion_danos |   umbral |   sensibilidad |   especificidad |   VPP |   VPN |   positivos_% |   beneficio_neto |
|-----------------:|---------:|---------------:|----------------:|------:|------:|--------------:|-----------------:|
|                2 |    0.333 |          0.792 |           0.973 | 0.681 | 0.986 |         8.681 |            0.045 |
|                3 |    0.25  |          0.818 |           0.972 | 0.677 | 0.988 |         9.022 |            0.051 |
|                4 |    0.2   |          0.852 |           0.955 | 0.588 | 0.991 |        10.804 |            0.052 |
|                6 |    0.143 |          0.868 |           0.95  | 0.576 | 0.991 |        11.259 |            0.057 |
|                9 |    0.1   |          0.918 |           0.922 | 0.486 | 0.993 |        14.102 |            0.06  |

### VNI a 6 meses

|   relacion_danos |   umbral |   sensibilidad |   especificidad |   VPP |   VPN |   positivos_% |   beneficio_neto |
|-----------------:|---------:|---------------:|----------------:|------:|------:|--------------:|-----------------:|
|                2 |    0.333 |          0.282 |           0.963 | 0.424 | 0.934 |         5.756 |            0.008 |
|                3 |    0.25  |          0.532 |           0.949 | 0.497 | 0.955 |         9.278 |            0.031 |
|                4 |    0.2   |          0.691 |           0.922 | 0.464 | 0.966 |        12.887 |            0.043 |
|                6 |    0.143 |          0.844 |           0.862 | 0.369 | 0.981 |        19.802 |            0.052 |
|                9 |    0.1   |          0.955 |           0.777 | 0.291 | 0.991 |        28.393 |            0.06  |

![Curva de decisión](figures/final_decision_synthetic.png)

## Equidad: ¿funciona igual en todos? (#30)

C-index, riesgo medio predicho frente a observado a 6 meses (Aalen-Johansen) y sensibilidad del nivel de alerta por subgrupo. Si un subgrupo va claramente peor, se dice en la app (nivel de confianza).

| subgrupo       |   pacientes |   C_N |   predicho_N_6m |   observado_N_6m |   C_R |   predicho_R_6m |   observado_R_6m |   sensibilidad_N |
|:---------------|------------:|------:|----------------:|-----------------:|------:|----------------:|-----------------:|-----------------:|
| Todos          |         600 | 0.966 |           0.073 |            0.075 | 0.893 |           0.1   |            0.087 |            0.852 |
| Mujeres        |         255 | 0.963 |           0.094 |            0.106 | 0.887 |           0.109 |            0.088 |            0.865 |
| Hombres        |         345 | 0.966 |           0.059 |            0.053 | 0.9   |           0.093 |            0.086 |            0.824 |
| < 65 años      |         461 | 0.97  |           0.072 |            0.07  | 0.907 |           0.098 |            0.081 |            0.868 |
| ≥ 65 años      |         141 | 0.955 |           0.078 |            0.09  | 0.851 |           0.106 |            0.106 |            0.808 |
| Inicio bulbar  |         180 | 0.846 |           0.348 |            0.396 | 0.905 |           0.116 |            0.063 |            0.903 |
| Inicio espinal |         420 | 0.967 |           0.029 |            0.022 | 0.897 |           0.093 |            0.096 |            0.739 |

## Qué ha aprendido el modelo

| evento   | descripcion                                 |    HR |   HR_IC95_inf |   HR_IC95_sup |   HR_por_DE |
|:---------|:--------------------------------------------|------:|--------------:|--------------:|------------:|
| N        | Inicio bulbar                               | 2.091 |         1.51  |         2.895 |       1.298 |
| N        | Subescala bulbar (habla, saliva, deglución) | 0.475 |         0.454 |         0.497 |       0.225 |
| N        | Deglución (ítem 3)                          | 0.603 |         0.53  |         0.688 |       0.697 |
| N        | Inicio bulbar × Deglución (ítem 3)          | 1.13  |         0.898 |         1.422 |       1.041 |
| R        | Velocidad de progresión (ΔFS, puntos/mes)   | 6.121 |         3.452 |        10.854 |       1.6   |
| R        | FVC (% del teórico)                         | 0.967 |         0.962 |         0.972 |       0.576 |
| R        | FVC mínima hasta ahora                      | 0.979 |         0.973 |         0.985 |       0.715 |

![Efectos](figures/final_efectos_hr_synthetic.png)

![Curvas de efecto](figures/final_curvas_synthetic.png)

