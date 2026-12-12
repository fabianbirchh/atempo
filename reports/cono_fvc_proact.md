# Cono de la FVC (#34) · datos: PRO-ACT

Modelo lineal por paciente con Bayes empírico: la pendiente de cada paciente se parece a la de pacientes con su misma velocidad (ΔFS) e inicio hasta que sus propias medidas dicen otra cosa.

- Población (5516 pacientes de entrenamiento): pendiente = -1.06 -1.84·ΔFS -0.58·inicio bulbar (puntos/mes) · variación entre pacientes τ = 2.44 · ruido de la medida σ = 7.6 puntos.

## Validación en pacientes de prueba

Visitas con FVC ≥ 50 % y una FVC medida ~h meses después (±45 días). Error = mediana del error absoluto (puntos de FVC). «Última FVC» = suponer que no cambia; «pendiente propia» = recta con solo sus medidas.

|   visitas |   horizonte_meses |   cobertura_80 |   error_cono |   error_ultima_fvc |   error_pendiente_propia |   error_cono_mismas_visitas |   cruzan_50_% |   auc_cruce_50 |   cobertura_con_1_medida |
|----------:|------------------:|---------------:|-------------:|-------------------:|-------------------------:|----------------------------:|--------------:|---------------:|-------------------------:|
|      3000 |                 3 |          0.857 |        5.385 |              6     |                    6.527 |                       5.48  |         9.867 |          0.899 |                    0.898 |
|      3000 |                 6 |          0.843 |        8.089 |             10.574 |                   10.97  |                       7.769 |        19.033 |          0.862 |                    0.881 |
|      1418 |                12 |          0.901 |       11.849 |             15.955 |                   17.521 |                      11.179 |        24.894 |          0.805 |                    0.953 |

- **cobertura_80**: qué parte de las medidas reales cae dentro del cono del 80 % (ideal ≈ 0,80).
- **auc_cruce_50**: capacidad de anticipar quién estará por debajo del 50 % a ese plazo.

