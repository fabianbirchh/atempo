# Modelos retadores e incertidumbre · datos: synthetic

Misma partición por paciente, mismas 28 variables (spec L) y mismas métricas que el modelo principal. Bosque aleatorio de supervivencia por causa (fallecimiento como censura; riesgo a 6 m = 1 − S(6 m)). Boosting: HistGradientBoosting para «evento antes de 6 meses» con pesos IPCW. Hiperparámetros elegidos en validación por paciente dentro del entrenamiento.

## Resultado en prueba

| modelo                             |   C_N |   IPA_N_6m |   pendiente_calib_N |   C_R |   IPA_R_6m |   pendiente_calib_R | explicable              |
|:-----------------------------------|------:|-----------:|--------------------:|------:|-----------:|--------------------:|:------------------------|
| Atempo (Cox por causa + LASSO)     | 0.973 |      0.648 |               1.625 | 0.884 |      0.148 |               1.034 | sí (HR por variable)    |
| Gradient boosting de supervivencia | 0.968 |      0.655 |               0.844 | 0.905 |      0.397 |               0.844 | no (cientos de árboles) |
| Bosque aleatorio de supervivencia  | 0.967 |      0.605 |               1.435 | 0.914 |      0.451 |               1.442 | no (cientos de árboles) |

## IC 95 % (bootstrap por paciente) · `dif_*` = retador − Cox

| métrica            |   IC_inf |   IC_sup |
|:-------------------|---------:|---------:|
| cox_c_N            |    0.963 |    0.98  |
| cox_ipa_N          |    0.577 |    0.698 |
| cox_c_R            |    0.856 |    0.909 |
| cox_ipa_R          |   -0.023 |    0.291 |
| boosting_c_N       |    0.952 |    0.977 |
| boosting_ipa_N     |    0.579 |    0.737 |
| boosting_c_R       |    0.874 |    0.93  |
| boosting_ipa_R     |    0.247 |    0.502 |
| bosque_c_N         |    0.952 |    0.977 |
| bosque_ipa_N       |    0.539 |    0.666 |
| bosque_c_R         |    0.895 |    0.934 |
| bosque_ipa_R       |    0.345 |    0.532 |
| dif_boosting_c_N   |   -0.012 |    0.001 |
| dif_boosting_ipa_N |   -0.045 |    0.066 |
| dif_boosting_c_R   |    0.002 |    0.039 |
| dif_boosting_ipa_R |    0.151 |    0.404 |
| dif_bosque_c_N     |   -0.013 |   -0.001 |
| dif_bosque_ipa_N   |   -0.066 |   -0.017 |
| dif_bosque_c_R     |    0.016 |    0.045 |
| dif_bosque_ipa_R   |    0.211 |    0.429 |

## Hiperparámetros elegidos

| kind     | event   | params                                                                                   |   seconds |
|:---------|:--------|:-----------------------------------------------------------------------------------------|----------:|
| boosting | N       | {'learning_rate': 0.05, 'max_leaf_nodes': 15, 'max_iter': 600, 'l2_regularization': 1.0} |  0.417974 |
| boosting | R       | {'learning_rate': 0.05, 'max_leaf_nodes': 15, 'max_iter': 600, 'l2_regularization': 1.0} |  0.30665  |
| bosque   | N       | {'n_estimators': 200, 'min_samples_leaf': 15, 'max_features': 'sqrt'}                    | 31.8294   |
| bosque   | R       | {'n_estimators': 200, 'min_samples_leaf': 50, 'max_features': 0.33}                      | 34.3353   |

## Incertidumbre por paciente (4 modelos de Cox bootstrap)

Ancho medio de la banda 10-90 del riesgo a 6 meses: sonda **1.9%**, VNI **4.4%**.

Frecuencia con la que cada variable entra en el modelo (estabilidad de la selección LASSO):

| variable           |    N |    R |
|:-------------------|-----:|-----:|
| kings_regions      | 1    | 0.75 |
| months_since_onset | 1    | 0.25 |
| bulbar             | 1    | 0    |
| bulbar_onset       | 1    | 0.5  |
| dfs                | 1    | 1    |
| slope_bulbar       | 1    | 0.5  |
| weight_missing     | 0.75 | 0.5  |
| slope_total        | 0.75 | 0.5  |
| weight_slope       | 0.75 | 0.5  |
| diag_delay_months  | 0.75 | 1    |
| fine               | 0.75 | 0.75 |
| orthopnea          | 0.5  | 1    |
| old_scale          | 0.5  | 0    |
| weight_loss_pct    | 0.5  | 0.25 |
| dyspnea            | 0.5  | 0.75 |
| riluzole           | 0.5  | 1    |
| age                | 0.5  | 1    |
| male               | 0.5  | 1    |
| bmi                | 0.5  | 0.5  |
| fvc_slope          | 0.5  | 1    |
| fvc_missing        | 0.25 | 0.25 |
| q3                 | 0.25 | 0    |
| fvc_last           | 0.25 | 1    |
| slope_resp12       | 0.25 | 0.25 |
| gross              | 0.25 | 0    |
| fvc_min            | 0    | 0.25 |

