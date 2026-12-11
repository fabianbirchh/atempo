# VOC-ALS · ¿la voz refleja la deglución?

Datos: 102 personas con ELA y 51 controles sanos, una visita cada una. Análisis reproducible con `python tools/analyze_voc.py`.

## 1. Quién está en VOC-ALS

| | ELA | Controles |
|---|---|---|
| Personas | 102 | 51 |
| Edad (mediana) | 64 | 63 |
| Hombres | 64% | 63% |
| Inicio bulbar | 20% | — |
| ALSFRS-R total (mediana, RIC) | 36 (29–41) | — |
| FVC % (mediana, RIC) | 85 (57–97) | — |
| Duración de la enfermedad, meses (mediana) | 15.5 | — |
| Ítem 3 deglución = 4 / 3 / 2 / ≤1 | 57 / 27 / 16 / 2 | — |
| Con gastrostomía (ítem 5b) | 1 | — |
| Ítem 12 ≤ 3 (criterio de VNI) | 13 | — |
| Estadio de King | 1: 29, 2: 27, 3: 32, 4A/B: 1, 4B: 13 | — |

## 2. ¿La voz distingue ELA de controles?

AUC por variable (0,5 = no distingue; > 0,5 = más alta en ELA; < 0,5 = más baja en ELA).

| Variable | Vocales | Sílabas PA/TA/KA | Habla |
|---|---|---|---|
| HNR (armónicos/ruido, dB) | 0.42 | 0.42 | 0.55 |
| Jitter (inestabilidad de frecuencia) | 0.63 | 0.59 | 0.50 |
| Shimmer (inestabilidad de amplitud) | 0.58 | 0.55 | 0.41 |
| Variabilidad de F0 (Hz) | 0.64 | 0.70 | 0.53 |
| F0 media (z por sexo) | 0.56 | 0.53 | 0.58 |

Modelo con todas las variables de voz (regresión logística, validación cruzada 5×20): **AUC 0.70 ± 0.09**.

## 3. En personas con ELA: ¿la voz se relaciona con la deglución?

Correlación de Spearman con el ítem 3 (deglución), la subescala bulbar y la FVC. Las 8 más fuertes:

| Variable | ρ deglución | p | ρ bulbar | ρ FVC |
|---|---|---|---|---|
| Cantagallo_Questionnaire | -0.63 | 0.000 | -0.73 | -0.32 |
| stdevF0Hz_vowels | -0.27 | 0.007 | -0.30 | -0.30 |
| stdevF0Hz_syll | -0.27 | 0.007 | -0.34 | -0.31 |
| localJitter_vowels | -0.22 | 0.026 | -0.21 | -0.23 |
| localJitter_speech | +0.22 | 0.027 | +0.28 | +0.12 |
| localShimmer_vowels | -0.21 | 0.032 | -0.17 | -0.14 |
| HNR_vowels | +0.17 | 0.096 | +0.11 | +0.10 |
| localShimmer_speech | +0.16 | 0.101 | +0.20 | +0.21 |

### ¿Detecta la voz que la deglución ya está afectada (ítem 3 ≤ 3: 45 de 102)?

| Modelo (regresión logística, validación cruzada 5×20) | AUC |
|---|---|
| Solo edad y sexo (referencia) | 0.54 ± 0.11 |
| Voz + edad y sexo | 0.63 ± 0.10 |
| Cuestionario Cantagallo + edad y sexo | 0.84 ± 0.08 |
| Voz + Cantagallo + edad y sexo | 0.78 ± 0.09 |

## 4. Qué significa para PEGasus

- VOC-ALS es **transversal** (una visita) y no está enlazado con PRO-ACT: **no entra en el modelo de tiempo**.
- Sirve como **prueba de concepto**: si la voz detecta la afectación bulbar, una grabación de 1 minuto en casa o en la consulta podría avisar antes de que caiga el ítem 3 → línea futura.
- Muestra pequeña (102 ELA): las AUC tienen incertidumbre (± indicado) y habría que validarlas fuera.

