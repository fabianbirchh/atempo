# Validación de los eventos con fechas reales de PRO-ACT (#32)

Fechas reales tomadas de la tabla de acontecimientos adversos. Solo pacientes con escala ALSFRS y con el procedimiento **después de su primera visita** y como mucho 45 días después de la última (si no, no podríamos haberlo visto). Diferencias en meses; negativo = nuestra regla lo detecta antes. «Misma visita» = ±45 días. Solo cifras agregadas.

## 1 · Gastrostomía (N)

Pacientes con gastrostomía registrada: **288** (10 ya la llevaban al entrar; **278** se la pusieron durante el seguimiento).

### ¿Cuándo la detecta nuestra regla (ítem 3 ≤ 1 o ítem 5b)?

|   pacientes |   detectado_alguna_vez_% |   antes_% |   misma_visita_% |   despues_% |   no_detectado_% |   diferencia_mediana_meses |   diferencia_p25_meses |   diferencia_p75_meses |
|------------:|-------------------------:|----------:|-----------------:|------------:|-----------------:|---------------------------:|-----------------------:|-----------------------:|
|         278 |                     83.8 |       0.7 |             69.8 |        13.3 |             16.2 |                        0.6 |                    0.3 |                    1.1 |

Con el evento de *necesidad* (pérdida de peso ≥ 10 %), como comparación:

|   pacientes |   detectado_alguna_vez_% |   antes_% |   misma_visita_% |   despues_% |   no_detectado_% |   diferencia_mediana_meses |   diferencia_p25_meses |   diferencia_p75_meses |
|------------:|-------------------------:|----------:|-----------------:|------------:|-----------------:|---------------------------:|-----------------------:|-----------------------:|
|         278 |                     45.3 |      10.1 |             23.7 |        11.5 |             54.7 |                       -0.1 |                   -1.2 |                    1.6 |

### ¿Cómo tragaban cuando se la pusieron? (ítem 3 en la última visita ≤ 4 meses antes)

|   ítem 3 |   pacientes |    % |
|---------:|------------:|-----:|
|        0 |           4 |  1.4 |
|        1 |          10 |  3.6 |
|        2 |         164 | 59   |
|        3 |          76 | 27.3 |
|        4 |          24 |  8.6 |

- Con el ítem 3 ≥ 2 (aún comían por boca, con dificultad): **95 %**. La gastrostomía se decide **antes** de que la deglución llegue a ≤ 1; nuestra regla la capta igualmente porque en la visita siguiente el paciente pasa a responder el ítem 5b (versión «con gastrostomía»). Es decir: nuestro evento N mide sobre todo **el momento en que se hizo la gastrostomía** (la decisión), con un desfase típico de una visita.

### ¿Con qué FVC? (guías: mejor con FVC > 50 %)

- FVC en los 4 meses previos a la gastrostomía real: mediana **49 %** (n = 263); con FVC < 50 %: **51 %** → llegaron tarde según las guías.
- FVC cuando nuestra regla detecta N (n = 1282): mediana **49 %**; con FVC < 50 %: **51 %**.

## 2 · Respiración (R)

Pacientes con fallo respiratorio, hipoventilación, ventilación mecánica o traqueostomía registrados durante el seguimiento: **555** (con escala revisada, donde R es definible: **344**).

### ¿Cuándo lo detecta nuestra regla (ítem 12 ≤ 3)?

|   pacientes |   detectado_alguna_vez_% |   antes_% |   misma_visita_% |   despues_% |   no_detectado_% |   diferencia_mediana_meses |   diferencia_p25_meses |   diferencia_p75_meses |
|------------:|-------------------------:|----------:|-----------------:|------------:|-----------------:|---------------------------:|-----------------------:|-----------------------:|
|         344 |                       57 |      21.2 |             28.5 |         7.3 |               43 |                       -0.3 |                   -4.1 |                    0.9 |

- FVC en los 4 meses previos: mediana **43 %** (n = 452).

## 3 · Qué significa

- **Detección:** qué parte de las gastrostomías reales recoge la escala y con qué desfase. Un desfase negativo significa que la escala marca la *necesidad* antes de que se haga el procedimiento.
- **Decisión frente a necesidad:** casi todas las gastrostomías se hicieron con el ítem 3 ≥ 2, así que el evento N refleja la decisión clínica real (que suele llegar antes de la incapacidad total para tragar). Es lo que queremos predecir: cuándo se va a plantear de verdad, para planificarlo a tiempo.
- **Llegar tarde:** el porcentaje de gastrostomías con FVC < 50 % es justo el problema que PEGasus quiere reducir.
- **Limitaciones:** los acontecimientos adversos solo se registran durante el ensayo y no todos los ensayos los codifican igual; una gastrostomía no registrada no significa que no ocurriera.

