# Ideas extra (M24) · validación cruzada en el entrenamiento

Criterio para quedarse (el mismo de M1-M6): ganar ≥ 0.003 de C o ≥ 0.005 de IPA en algún evento sin perder > 0.005 de C ni > 0.01 de IPA en ninguno. «Factor principal igual»: en una muestra fija de visitas, % de pares de modelos de pliegue que eligen el mismo factor principal.

| candidato   |   l1_ratio |    C_N |   IPA_N |   variables_N |   factor_principal_igual_N_% |    C_R |   IPA_R |   variables_R |   factor_principal_igual_R_% |   dC_N |   dIPA_N |    dC_R |   dIPA_R | decision   |
|:------------|-----------:|-------:|--------:|--------------:|-----------------------------:|-------:|--------:|--------------:|-----------------------------:|-------:|---------:|--------:|---------:|:-----------|
| ref         |        0.9 | 0.8602 |  0.2239 |          17.6 |                         89   | 0.7581 |  0.1315 |          18.6 |                         80.1 | 0      |   0      |  0      |   0      | referencia |
| EN70        |        0.7 | 0.8612 |  0.2255 |          20.2 |                         89   | 0.7576 |  0.1317 |          19.2 |                         81.1 | 0.0009 |   0.0016 | -0.0004 |   0.0002 | no mejora  |
| EN50        |        0.5 | 0.8612 |  0.2254 |          21.4 |                         90.3 | 0.7586 |  0.1335 |          20.8 |                         81.8 | 0.0009 |   0.0015 |  0.0006 |   0.002  | no mejora  |

Tiempo: 220 s