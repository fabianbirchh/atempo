# Datos sintéticos con formato PRO-ACT

> ⚠️ **No son datos reales ni clínicamente fiables.** Sirven para programar y probar el flujo completo, y para la **demo pública**, sin tocar datos de pacientes. No sacar conclusiones médicas de ellos.

Generados con `tools/generate_synthetic.py` (3.000 pacientes, semilla 42):

```bash
python tools/generate_synthetic.py --n 3000 --seed 42 --out data/synthetic
```

## Archivos

| Archivo | Una fila por | Columnas clave |
|---|---|---|
| `PROACT_ALSFRS.csv` | visita | `Q1_Speech`…`Q9_Climbing_Stairs`, `Q5a_…`/`Q5b_…`, `Q10_Respiratory` (escala antigua), `R_1_Dyspnea`, `R_2_Orthopnea`, `R_3_Respiratory_Insufficiency`, `ALSFRS_Total`, `ALSFRS_R_Total`, `ALSFRS_Delta` |
| `PROACT_FVC.csv` | medición | `pct_of_Normal_Trial_1..3`, `Subject_Liters_Trial_1..3`, `Forced_Vital_Capacity_Delta` |
| `PROACT_VITALSIGNS.csv` | medición | `Weight` (kg), `Height` (cm), `Vital_Signs_Delta` |
| `PROACT_DEMOGRAPHICS.csv` | paciente | `Age`, `Sex` |
| `PROACT_ALSHISTORY.csv` | paciente | `Site_of_Onset` (`Onset: Bulbar` / `Onset: Limb`), `Onset_Delta`, `Diagnosis_Delta` (días, negativos) |
| `PROACT_DEATHDATA.csv` | paciente | `Subject_Died`, `Death_Days` |
| `PROACT_RILUZOLE.csv` | paciente | `Subject_used_Riluzole` |
| `_GROUND_TRUTH.csv` | paciente | **La "verdad" de la simulación**: fechas reales de N, PEG, FVC < 50 %, VNI y muerte; ensayo; velocidad de progresión. **Solo para comprobar vuestro código de detección de eventos**; no usar como variable del modelo. |

Todos los tiempos (`*_Delta`, `*_Days`) son **días relativos al inicio del ensayo**, como en PRO-ACT.

## Lo que imita (a propósito)
- **Dos versiones de la escala:** el 25 % de los pacientes están en ensayos con la escala antigua (`Q10_Respiratory`, sin `R_1..R_3`).
- **Ítem 5a → 5b** cuando el paciente ya lleva gastrostomía; **ítem 3 ≤ 1** con sonda; **ítem 12 ≤ 3** con VNI.
- **Censura:** ensayos de 6 a 18 meses + abandonos; seguimiento vital hasta 12 meses después del ensayo.
- **Pacientes que ya empiezan con el evento** en la primera visita (~16 % para N, ~7 % para R).
- **Heterogeneidad:** inicio bulbar (~27 %) vs. espinal; a unos les falla antes la respiración y a otros la deglución.
- **Valores que faltan:** ~15 % de las FVC y ~10 % de los pesos; visitas con fechas irregulares.
- Ruido de medida en los ítems, en la FVC (3 intentos) y en el peso.

## Cifras de referencia (aprox.)
| | Sintético |
|---|---|
| Visitas por paciente | ~6 |
| Puntuación inicial | ~36 ± 9 |
| Caída de la escala | ~0,7 puntos/mes (mediana) |
| FVC inicial | ~82 % |
| Fallecidos (incl. tras el ensayo) | ~19 % |

## Diferencias que puede haber con PRO-ACT real
- Los **nombres exactos de columnas** y la codificación (p. ej. `Sex`, `Site_of_Onset`) hay que **verificarlos con el diccionario de datos** real.
- El **identificador de ensayo** solo está en `_GROUND_TRUTH.csv`. Comprobad si el PRO-ACT real lo incluye antes de planear la validación dejando fuera ensayos enteros.
- El PRO-ACT real tiene más tablas (analíticas, medicación concomitante, etc.) y unidades mezcladas.
