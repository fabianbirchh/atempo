# Modelos retadores e incertidumbre · datos: PRO-ACT

Misma partición por paciente, mismas 28 variables (spec L) y mismas métricas que el modelo principal. Bosque aleatorio de supervivencia por causa (fallecimiento como censura; riesgo a 6 m = 1 − S(6 m)). Boosting: HistGradientBoosting para «evento antes de 6 meses» con pesos IPCW. Hiperparámetros elegidos en validación por paciente dentro del entrenamiento.

## Resultado en prueba

| modelo                                           |   C_N |   IPA_N_6m |   pendiente_calib_N |   C_R |   IPA_R_6m |   pendiente_calib_R | explicable              |
|:-------------------------------------------------|------:|-----------:|--------------------:|------:|-----------:|--------------------:|:------------------------|
| Atempo (Cox por causa + LASSO)                   | 0.882 |      0.271 |               1.288 | 0.784 |      0.13  |               1.139 | sí (HR por variable)    |
| Gradient boosting (estilo XGBoost, evento a 6 m) | 0.884 |      0.285 |               0.978 | 0.767 |      0.11  |               0.785 | no (cientos de árboles) |
| Bosque aleatorio de supervivencia                | 0.889 |      0.284 |               1.283 | 0.786 |      0.141 |               1.128 | no (cientos de árboles) |

## IC 95 % (bootstrap por paciente) · `dif_*` = retador − Cox

| métrica            |   IC_inf |   IC_sup |
|:-------------------|---------:|---------:|
| cox_c_N            |    0.869 |    0.896 |
| cox_ipa_N          |    0.232 |    0.304 |
| cox_c_R            |    0.759 |    0.806 |
| cox_ipa_R          |    0.082 |    0.173 |
| boosting_c_N       |    0.87  |    0.896 |
| boosting_ipa_N     |    0.236 |    0.332 |
| boosting_c_R       |    0.745 |    0.789 |
| boosting_ipa_R     |    0.049 |    0.169 |
| bosque_c_N         |    0.877 |    0.9   |
| bosque_ipa_N       |    0.246 |    0.319 |
| bosque_c_R         |    0.765 |    0.808 |
| bosque_ipa_R       |    0.093 |    0.185 |
| dif_boosting_c_N   |   -0.005 |    0.009 |
| dif_boosting_ipa_N |   -0.012 |    0.039 |
| dif_boosting_c_R   |   -0.032 |   -0.003 |
| dif_boosting_ipa_R |   -0.056 |    0.016 |
| dif_bosque_c_N     |    0.001 |    0.013 |
| dif_bosque_ipa_N   |   -0.003 |    0.028 |
| dif_bosque_c_R     |   -0.008 |    0.014 |
| dif_bosque_ipa_R   |   -0.006 |    0.032 |

## Hiperparámetros elegidos

| kind     | event   | params                                                                                   |   seconds |
|:---------|:--------|:-----------------------------------------------------------------------------------------|----------:|
| boosting | N       | {'learning_rate': 0.05, 'max_leaf_nodes': 15, 'max_iter': 600, 'l2_regularization': 1.0} |   3.86898 |
| boosting | R       | {'learning_rate': 0.1, 'max_leaf_nodes': 7, 'max_iter': 400, 'l2_regularization': 0.0}   |   1.53507 |
| bosque   | N       | {'n_estimators': 200, 'min_samples_leaf': 50, 'max_features': 0.33}                      |  82.0477  |
| bosque   | R       | {'n_estimators': 200, 'min_samples_leaf': 15, 'max_features': 'sqrt'}                    |  13.9299  |

## Incertidumbre por paciente (50 modelos de Cox bootstrap)

Ancho medio de la banda 10-90 del riesgo a 6 meses: sonda **2.8%**, VNI **6.5%**.

Frecuencia con la que cada variable entra en el modelo (estabilidad de la selección LASSO):

| variable           |    N |    R |
|:-------------------|-----:|-----:|
| age                | 1    | 1    |
| bulbar_onset       | 1    | 0.24 |
| bulbar             | 1    | 0.2  |
| fvc_last           | 1    | 1    |
| weight_loss_pct    | 1    | 0.5  |
| months_since_onset | 1    | 0.7  |
| old_scale          | 1    | 0    |
| q3                 | 1    | 0.8  |
| bmi                | 0.98 | 0.98 |
| creatinine         | 0.94 | 1    |
| weight_slope       | 0.94 | 0.44 |
| dfs                | 0.88 | 0.98 |
| chloride           | 0.76 | 1    |
| kings_regions      | 0.74 | 1    |
| fvc_slope          | 0.64 | 1    |
| riluzole           | 0.62 | 0.18 |
| fvc_min            | 0.58 | 0.02 |
| fvc_missing        | 0.54 | 0.88 |
| orthopnea          | 0.46 | 1    |
| slope_total        | 0.44 | 0.5  |
| albumin            | 0.42 | 0.34 |
| fine               | 0.42 | 0.68 |
| dyspnea            | 0.34 | 1    |
| slope_resp12       | 0.26 | 0.06 |
| bicarbonate        | 0.24 | 0.66 |
| male               | 0.14 | 0.98 |
| weight_missing     | 0.12 | 0.34 |
| lab_missing        | 0.08 | 1    |
| slope_bulbar       | 0.06 | 0.04 |
| diag_delay_months  | 0.02 | 0.22 |
| gross              | 0.02 | 0.96 |

