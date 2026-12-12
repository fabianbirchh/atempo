# Ideas nuevas para el modelo (M29-M35) · validación cruzada en el entrenamiento · proact

Referencia: el modelo actual (analíticas, l1_ratio 0,9, penalización 0.005). Cada idea se añade por separado; 5 pliegues por paciente, solo con pacientes de entrenamiento (la prueba no se toca).
Criterio para quedarse (el mismo de M1-M6 y M24): ganar ≥ 0.003 de C o ≥ 0.005 de IPA en algún evento sin perder > 0.005 de C ni > 0.01 de IPA en ninguno. EE = error estándar de la diferencia, pliegue a pliegue: una ganancia menor que 2 EE puede ser ruido.

## Qué se ha podido construir

| grupo   | idea                                                  | estado               | variables_usables         |
|:--------|:------------------------------------------------------|:---------------------|:--------------------------|
| M29 VIT | Frecuencia respiratoria y pulso                       | ok: resp_rate, pulse | resp_rate, pulse          |
| M30 SVC | Capacidad vital lenta (% del teórico)                 | ok                   | svc_pct                   |
| M31 ACC | Aceleración (pendiente reciente − pendiente media)    | ok                   | accel_total, accel_bulbar |
| M32 MAN | Escritura (ítem 4) y cortar la comida (ítem 5a)       | ok: q4, q5a          | q4, q5a                   |
| M33 PES | Peso perdido en los últimos 3 meses (%)               | ok                   | weight_loss_3m_pct        |
| M34 ESC | El Escorial (0 sospechosa … 3 definitiva)             | ok                   | el_escorial               |
| M35 AE  | Antecedente de aspiración, atragantamiento o neumonía | ok                   | ae_aspiration             |

## Resultado por idea

| candidato   |    C_N |   IPA_N |   variables_N |    C_R |   IPA_R |   variables_R |    dC_N |   dIPA_N |   EE_dC_N |   EE_dIPA_N |    dC_R |   dIPA_R |   EE_dC_R |   EE_dIPA_R | decision                   |
|:------------|-------:|--------:|--------------:|-------:|--------:|--------------:|--------:|---------:|----------:|------------:|--------:|---------:|----------:|------------:|:---------------------------|
| ref         | 0.8602 |  0.2239 |          17.6 | 0.7581 |  0.1315 |          18.6 |  0      |   0      |    0      |      0      |  0      |   0      |    0      |      0      | referencia                 |
| ref+VIT     | 0.8604 |  0.2241 |          18.6 | 0.7619 |  0.1349 |          20.8 |  0.0002 |   0.0002 |    0.0003 |      0.0005 |  0.0038 |   0.0034 |    0.0008 |      0.0016 | ✅ se queda                |
| ref+SVC     | 0.8602 |  0.2238 |          17.6 | 0.7581 |  0.1315 |          18.6 | -0      |  -0      |    0      |      0.0004 |  0      |   0      |    0      |      0      | ❌ no mejora lo suficiente |
| ref+ACC     | 0.8602 |  0.2241 |          17.8 | 0.7581 |  0.1315 |          18.6 |  0      |   0.0002 |    0      |      0.0001 |  0      |   0.0001 |    0      |      0.0001 | ❌ no mejora lo suficiente |
| ref+MAN     | 0.8602 |  0.2238 |          17.6 | 0.7587 |  0.1323 |          18.8 | -0.0001 |  -0      |    0      |      0.0002 |  0.0006 |   0.0009 |    0.0002 |      0.0005 | ❌ no mejora lo suficiente |
| ref+PES     | 0.8603 |  0.2241 |          18.4 | 0.7584 |  0.1326 |          19   |  0      |   0.0003 |    0      |      0.0002 |  0.0004 |   0.0011 |    0.0004 |      0.0006 | ❌ no mejora lo suficiente |
| ref+ESC     | 0.8607 |  0.2249 |          19.2 | 0.7576 |  0.1309 |          19.2 |  0.0005 |   0.001  |    0.0005 |      0.0018 | -0.0004 |  -0.0006 |    0.0005 |      0.0005 | ❌ no mejora lo suficiente |
| ref+AE      | 0.8603 |  0.2239 |          18.6 | 0.7581 |  0.1315 |          18.6 |  0      |   0      |    0      |      0.0001 |  0      |   0      |    0      |      0      | ❌ no mejora lo suficiente |

## Las variables nuevas: ¿las elige el modelo y en qué sentido?

«elegida»: en cuántos pliegues la deja LASSO. HR por unidad de la variable (media de los pliegues que la eligen). «sentido»: si va en la dirección clínica esperada (— = sin expectativa clara).

| grupo   | variable                                              |   cobertura_% | elegida_N   |   HR_por_unidad_N | sentido_N   | elegida_R   |   HR_por_unidad_R | sentido_R   |
|:--------|:------------------------------------------------------|--------------:|:------------|------------------:|:------------|:------------|------------------:|:------------|
| M29 VIT | Frecuencia respiratoria (rpm)                         |          71.3 | 0/5         |           nan     | —           | 5/5         |             1.034 | ✅          |
| M29 VIT | Pulso (lpm)                                           |          66   | 5/5         |             1.007 | —           | 5/5         |             1.012 | —           |
| M30 SVC | Capacidad vital lenta (% del teórico)                 |          30.1 | 0/5         |           nan     | —           | 0/5         |           nan     | —           |
| M31 ACC | Aceleración del ALSFRS-R (puntos/mes)                 |          74.5 | 0/5         |           nan     | —           | 0/5         |           nan     | —           |
| M31 ACC | Aceleración bulbar (puntos/mes)                       |          74.6 | 0/5         |           nan     | —           | 0/5         |           nan     | —           |
| M32 MAN | Escritura (ítem 4)                                    |         100   | 0/5         |           nan     | —           | 5/5         |             1.081 | —           |
| M32 MAN | Cortar la comida (ítem 5a)                            |          93.1 | 3/5         |             0.942 | ✅          | 0/5         |           nan     | —           |
| M33 PES | Peso perdido en 3 meses (%)                           |          40.5 | 4/5         |             1.018 | ✅          | 3/5         |             1.022 | —           |
| M34 ESC | El Escorial (certeza diagnóstica)                     |          54.6 | 5/5         |             1.258 | —           | 3/5         |             1.125 | —           |
| M35 AE  | Antecedente de aspiración, atragantamiento o neumonía |         100   | 3/5         |             1.518 | ✅          | 0/5         |           nan     | —           |

MiToS no se prueba: sus dominios de deglución y respiración usan los mismos ítems que definen nuestros eventos (3 y 12).

Tiempo: 735 s
