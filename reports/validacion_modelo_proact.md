# Validación de lo que enseña la ficha · modelo v6

Pacientes de prueba (no vistos al entrenar). Solo cifras agregadas.

## 1 · «Si aparece uno de los dos, ¿cuál antes?» (#21)

Visitas con sonda o VNI en los 12 meses siguientes: **1802** (324 pacientes); la VNI llegó primero en el 61.5 % (empates en la misma visita, excluidos: 6.8 %).

- AUC: **0.871** (IC 95 % 0.852-0.885) · acierto con corte 50 %: 78.4 % · pendiente de calibración: 1.20

Lo que dice la ficha frente a lo que pasó:

| texto       |   visitas |   pacientes |   predicho_R_primero |   observado_R_primero |
|:------------|----------:|------------:|---------------------:|----------------------:|
| cualquiera  |       269 |         120 |                0.502 |                 0.398 |
| deglución   |       437 |         122 |                0.222 |                 0.19  |
| respiración |      1096 |         230 |                0.83  |                 0.839 |

Por quintiles de lo predicho:

|   dec |   predicho |   observado |   visitas |
|------:|-----------:|------------:|----------:|
|     0 |      0.191 |       0.188 |       361 |
|     1 |      0.478 |       0.358 |       360 |
|     2 |      0.719 |       0.653 |       360 |
|     3 |      0.849 |       0.914 |       360 |
|     4 |      0.931 |       0.964 |       361 |

## 2 · Explicaciones: fidelidad y estabilidad (#22-#23)

| evento   |   pacientes |   R² 3 factores vs riesgo total |   peso de los 3 factores (mediana %) |   mismo sentido que el total % |   factor principal igual en bootstrap (mediana %) |   pacientes con factor estable (≥ 80 % de modelos) % |   solape del top-3 % |   pacientes con dominio estable (≥ 80 %) % |
|:---------|------------:|--------------------------------:|-------------------------------------:|-------------------------------:|--------------------------------------------------:|-----------------------------------------------------:|---------------------:|-------------------------------------------:|
| N        |         518 |                           0.894 |                                 55.4 |                             95 |                                                94 |                                                 67.6 |                 86.7 |                                       72.4 |
| R        |         340 |                           0.788 |                                 45.1 |                             85 |                                                84 |                                                 56.2 |                 77.3 |                                       62.4 |

Factor principal (N): bulbar 38.0 %, q3 22.8 %, fvc 18.5 %, months_since_onset 7.5 %, bulbar_onset 5.0 %, age 2.9 %, bmi 1.5 %, weight 1.5 %

Factor principal (R): fvc 33.5 %, creatinine 15.3 %, dyspnea 11.5 %, age 10.6 %, chloride 7.6 %, kings_regions 6.5 %, male 5.9 %, gross 2.6 %

## 3 · Robustez entre épocas (M8): entrenar con una escala y probar en la otra

Solo sonda: la VNI no se puede definir con la escala antigua.

| entrena → prueba   |   pacientes_entrena |   pacientes_prueba |   eventos_N_prueba |   C_N_otra_epoca |   C_N_modelo_todo |   IPA_N_otra_epoca |   IPA_N_modelo_todo |   pred_6m_otra_epoca |   obs_6m |
|:-------------------|--------------------:|-------------------:|-------------------:|-----------------:|------------------:|-------------------:|--------------------:|---------------------:|---------:|
| revisada → antigua |                4950 |                691 |                596 |            0.886 |             0.891 |              0.182 |               0.233 |                0.118 |    0.079 |
| antigua → revisada |                2586 |               1194 |               1242 |            0.86  |             0.877 |              0.189 |               0.286 |                0.068 |    0.118 |

## 4 · Rendimiento según el momento de la enfermedad (C-index a 6 meses)

Grupos con < 30 pacientes o < 20 eventos: sin C-index.

| dimensión                    | grupo      |   pacientes |   visitas |   eventos_N |     C_N |   eventos_R |     C_R |
|:-----------------------------|:-----------|------------:|----------:|------------:|--------:|------------:|--------:|
| Meses desde la 1.ª visita    | 1.ª visita |        1814 |      2388 |         351 |   0.866 |         267 |   0.741 |
| Meses desde la 1.ª visita    | 0,5-6      |        1806 |      7896 |         976 |   0.889 |         837 |   0.799 |
| Meses desde la 1.ª visita    | 6-12       |        1396 |      4304 |         384 |   0.888 |         330 |   0.789 |
| Meses desde la 1.ª visita    | 12-24      |         740 |      2198 |         103 |   0.85  |          64 |   0.663 |
| Meses desde la 1.ª visita    | > 24       |          42 |       168 |          23 |   0.792 |          14 | nan     |
| Estadio de King's (regiones) | 0          |          38 |       124 |           3 | nan     |           3 | nan     |
| Estadio de King's (regiones) | 1          |         636 |      2945 |         250 |   0.939 |         193 |   0.812 |
| Estadio de King's (regiones) | 2          |        1232 |      5683 |         450 |   0.908 |         544 |   0.753 |
| Estadio de King's (regiones) | 3          |        1378 |      8231 |        1135 |   0.811 |         772 |   0.762 |
| FVC (%)                      | < 50       |         624 |      2395 |         444 |   0.766 |         212 |   0.606 |
| FVC (%)                      | 50-65      |         782 |      2145 |         385 |   0.801 |         305 |   0.695 |
| FVC (%)                      | 65-80      |        1020 |      3292 |         446 |   0.853 |         427 |   0.704 |
| FVC (%)                      | ≥ 80       |        1150 |      6871 |         424 |   0.898 |         352 |   0.751 |
| Meses desde el inicio        | < 12       |         441 |      1528 |         263 |   0.882 |         179 |   0.766 |
| Meses desde el inicio        | 12-24      |        1171 |      6486 |         879 |   0.888 |         800 |   0.781 |
| Meses desde el inicio        | 24-36      |        1016 |      4839 |         428 |   0.876 |         277 |   0.805 |
| Meses desde el inicio        | ≥ 36       |         555 |      3436 |         180 |   0.885 |         159 |   0.796 |
