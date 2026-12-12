# Cono de la FVC (#34) · datos: synthetic

Modelo lineal por paciente con Bayes empírico: la pendiente de cada paciente se parece a la de pacientes con su misma velocidad (ΔFS) e inicio hasta que sus propias medidas dicen otra cosa.

- Población (1951 pacientes de entrenamiento): pendiente = -0.76 -1.95·ΔFS -0.01·inicio bulbar (puntos/mes) · variación entre pacientes τ = 1.64 · ruido de la medida σ = 4.4 puntos.

## Validación en pacientes de prueba

Visitas con FVC ≥ 50 % y una FVC medida ~h meses después (±45 días). Error = mediana del error absoluto (puntos de FVC). «Última FVC» = suponer que no cambia; «pendiente propia» = recta con solo sus medidas.

|   visitas |   horizonte_meses |   cobertura_80 |   error_cono |   error_ultima_fvc |   error_pendiente_propia |   error_cono_mismas_visitas |   cruzan_50_% |   auc_cruce_50 |   cobertura_con_1_medida |
|----------:|------------------:|---------------:|-------------:|-------------------:|-------------------------:|----------------------------:|--------------:|---------------:|-------------------------:|
|      2478 |                 3 |          0.817 |        4.649 |                5.4 |                    5.964 |                       4.594 |         5.771 |          0.975 |                    0.833 |
|      1731 |                 6 |          0.841 |        6.594 |                9.4 |                    8.783 |                       6.41  |        12.247 |          0.962 |                    0.839 |
|       500 |                12 |          0.898 |        9.98  |               20.9 |                   19.152 |                       9.582 |        26.2   |          0.918 |                    0.904 |

- **cobertura_80**: qué parte de las medidas reales cae dentro del cono del 80 % (ideal ≈ 0,80).
- **auc_cruce_50**: capacidad de anticipar quién estará por debajo del 50 % a ese plazo.

