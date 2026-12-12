"""
Análisis de VOC-ALS: ¿la voz refleja la afectación de la deglución?

    python tools/analyze_voc.py            # lee data/voc/VOC-ALS.xlsx → reports/voc_als.md

VOC-ALS (Synapse syn53009474): 102 personas con ELA + 51 controles sanos, UNA
visita cada una. Variables acústicas (Praat) de vocales sostenidas (A, E, I, O, U),
sílabas (PA, TA, KA) y habla (monólogo, lectura, días de la semana), más la
ALSFRS-R por ítems, FVC, estadio de King y el cuestionario Cantagallo de disartria.

Es transversal: NO sirve para predecir CUÁNDO, pero sí para ver si la voz
detecta la afectación bulbar (deglución) → posible señal temprana para PEGasus.
Solo se escriben resultados agregados.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "voc" / "VOC-ALS.xlsx"
OUT = ROOT / "reports" / "voc_als.md"

VOWELS = ["A", "E", "I", "O", "U"]
SYLL = ["PA", "TA", "KA"]
SPEECH = ["monologue", "reading", "weekdays"]
METRICS = {"HNR": "HNR (armónicos/ruido, dB)", "localJitter": "Jitter (inestabilidad de frecuencia)",
           "localShimmer": "Shimmer (inestabilidad de amplitud)", "stdevF0Hz": "Variabilidad de F0 (Hz)",
           "F0z": "F0 media (z por sexo)"}


def load() -> pd.DataFrame:
    df = pd.read_excel(SRC, "VOC-ALS_Data", header=1)
    df.columns = [c.strip() for c in df.columns]
    num = [c for c in df.columns if c not in {"ID", "Sex", "Category", "OnsetRegion", "Therapy", "GeneticTest",
                                               "Revised_ElEscorial_Criteria", "KingClinicalStage"}]
    df[num] = df[num].apply(pd.to_numeric, errors="coerce")
    df["als"] = (df["Category"] == "ALS").astype(int)
    df["male"] = (df["Sex"].str.strip() == "M").astype(int)
    r = lambda k: df[f"ALSFRS-R_{k}Subscore"]  # noqa: E731
    df["q3"] = r("Swallowing")
    df["bulbar"] = r("Speech") + r("Salivation") + r("Swallowing")
    df["resp"] = r("Dyspnea") + r("Orthopnea") + r("BreathingInsufficiency")
    # F0 depende del sexo: z respecto a los controles sanos del mismo sexo
    for task in VOWELS + SYLL + SPEECH:
        c = f"meanF0Hz_{task}"
        ref = df[df["als"] == 0].groupby("male")[c].agg(["mean", "std"])
        df[f"F0z_{task}"] = (df[c] - df["male"].map(ref["mean"])) / df["male"].map(ref["std"])
    # Resumen por métrica: media de las 5 vocales sostenidas y de las 3 sílabas
    for m in METRICS:
        df[f"{m}_vowels"] = df[[f"{m}_{v}" for v in VOWELS]].mean(axis=1)
        df[f"{m}_syll"] = df[[f"{m}_{s}" for s in SYLL]].mean(axis=1)
        df[f"{m}_speech"] = df[[f"{m}_{s}" for s in SPEECH]].mean(axis=1)
    return df


def auc_rank(y, x) -> float:
    """AUC = P(x de un caso > x de un no-caso), sin modelo."""
    pos, neg = x[y == 1].dropna(), x[y == 0].dropna()
    if len(pos) == 0 or len(neg) == 0:
        return np.nan
    return mannwhitneyu(pos, neg).statistic / (len(pos) * len(neg))


def cv_auc(X: pd.DataFrame, y: pd.Series, seed: int = 0) -> tuple[float, float]:
    model = make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=2000))
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=20, random_state=seed)
    s = cross_val_score(model, X.fillna(X.median()), y, cv=cv, scoring="roc_auc")
    return float(s.mean()), float(s.std())


def main() -> None:
    warnings.filterwarnings("ignore")   # avisos numéricos de BLAS en macOS, sin efecto en el resultado
    df = load()
    als = df[df["als"] == 1].copy()
    lines = ["# VOC-ALS · ¿la voz refleja la deglución?", "",
             f"Datos: {len(als)} personas con ELA y {int((df['als'] == 0).sum())} controles sanos, una visita cada una. "
             "Análisis reproducible con `python tools/analyze_voc.py`.", ""]

    # 1. Descripción
    king = als["KingClinicalStage"].astype(str).value_counts().to_dict()
    lines += ["## 1. Quién está en VOC-ALS", "",
              "| | ELA | Controles |", "|---|---|---|",
              f"| Personas | {len(als)} | {int((df['als'] == 0).sum())} |",
              f"| Edad (mediana) | {als['Age (years)'].median():.0f} | {df.loc[df.als == 0, 'Age (years)'].median():.0f} |",
              f"| Hombres | {als['male'].mean():.0%} | {df.loc[df.als == 0, 'male'].mean():.0%} |",
              f"| Inicio bulbar | {(als['OnsetRegion'] == 'bulbar').mean():.0%} | — |",
              f"| ALSFRS-R total (mediana, RIC) | {als['ALSFRS-R_TotalScore'].median():.0f} "
              f"({als['ALSFRS-R_TotalScore'].quantile(.25):.0f}–{als['ALSFRS-R_TotalScore'].quantile(.75):.0f}) | — |",
              f"| FVC % (mediana, RIC) | {als['FVC%'].median():.0f} ({als['FVC%'].quantile(.25):.0f}–{als['FVC%'].quantile(.75):.0f}) | — |",
              f"| Duración de la enfermedad, meses (mediana) | {als['DiseaseDuration'].median():.1f} | — |",
              f"| Ítem 3 deglución = 4 / 3 / 2 / ≤1 | {(als.q3 == 4).sum()} / {(als.q3 == 3).sum()} / {(als.q3 == 2).sum()} / {(als.q3 <= 1).sum()} | — |",
              f"| Con gastrostomía (ítem 5b) | {als['ALSFRS-R_CuttingFoodWithGastrostomySubscore'].notna().sum()} | — |",
              f"| Ítem 12 ≤ 3 (criterio de VNI) | {(als['ALSFRS-R_BreathingInsufficiencySubscore'] <= 3).sum()} | — |",
              f"| Estadio de King | {', '.join(f'{k}: {v}' for k, v in sorted(king.items()))} | — |", ""]

    # 2. ELA vs controles
    lines += ["## 2. ¿La voz distingue ELA de controles?", "",
              "AUC por variable (0,5 = no distingue; > 0,5 = más alta en ELA; < 0,5 = más baja en ELA).", "",
              "| Variable | Vocales | Sílabas PA/TA/KA | Habla |", "|---|---|---|---|"]
    for m, name in METRICS.items():
        lines.append(f"| {name} | " + " | ".join(f"{auc_rank(df['als'], df[f'{m}_{g}']):.2f}"
                                                for g in ["vowels", "syll", "speech"]) + " |")
    voice_cols = [f"{m}_{g}" for m in METRICS for g in ["vowels", "syll", "speech"]]
    a, s = cv_auc(df[voice_cols], df["als"])
    lines += ["", f"Modelo con todas las variables de voz (regresión logística, validación cruzada 5×20): "
                  f"**AUC {a:.2f} ± {s:.2f}**.", ""]

    # 3. Dentro de la ELA: voz y deglución
    rows = []
    for c in voice_cols + ["Cantagallo_Questionnaire"]:
        r_q3 = spearmanr(als[c], als["q3"], nan_policy="omit")
        r_b = spearmanr(als[c], als["bulbar"], nan_policy="omit")
        r_f = spearmanr(als[c], als["FVC%"], nan_policy="omit")
        rows.append((c, r_q3.correlation, r_q3.pvalue, r_b.correlation, r_f.correlation))
    cor = pd.DataFrame(rows, columns=["variable", "rho_q3", "p_q3", "rho_bulbar", "rho_fvc"]) \
        .sort_values("rho_q3", key=abs, ascending=False)
    lines += ["## 3. En personas con ELA: ¿la voz se relaciona con la deglución?", "",
              "Correlación de Spearman con el ítem 3 (deglución), la subescala bulbar y la FVC. Las 8 más fuertes:", "",
              "| Variable | ρ deglución | p | ρ bulbar | ρ FVC |", "|---|---|---|---|---|"]
    for _, r in cor.head(8).iterrows():
        lines.append(f"| {r['variable']} | {r['rho_q3']:+.2f} | {r['p_q3']:.3f} | {r['rho_bulbar']:+.2f} | {r['rho_fvc']:+.2f} |")

    y = (als["q3"] <= 3).astype(int)
    base = ["Age (years)", "male"]
    a_v, s_v = cv_auc(als[voice_cols + base], y)
    a_c, s_c = cv_auc(als[["Cantagallo_Questionnaire"] + base], y)
    a_b, s_b = cv_auc(als[base], y)
    a_vc, s_vc = cv_auc(als[voice_cols + ["Cantagallo_Questionnaire"] + base], y)
    lines += ["", f"### ¿Detecta la voz que la deglución ya está afectada (ítem 3 ≤ 3: {int(y.sum())} de {len(y)})?", "",
              "| Modelo (regresión logística, validación cruzada 5×20) | AUC |", "|---|---|",
              f"| Solo edad y sexo (referencia) | {a_b:.2f} ± {s_b:.2f} |",
              f"| Voz + edad y sexo | {a_v:.2f} ± {s_v:.2f} |",
              f"| Cuestionario Cantagallo + edad y sexo | {a_c:.2f} ± {s_c:.2f} |",
              f"| Voz + Cantagallo + edad y sexo | {a_vc:.2f} ± {s_vc:.2f} |", ""]

    lines += ["## 4. Qué significa para PEGasus", "",
              "- VOC-ALS es **transversal** (una visita) y no está enlazado con PRO-ACT: **no entra en el modelo de tiempo**.",
              "- Sirve como **prueba de concepto**: si la voz detecta la afectación bulbar, una grabación de 1 minuto en "
              "casa o en la consulta podría avisar antes de que caiga el ítem 3 → línea futura.",
              "- Muestra pequeña (102 ELA): las AUC tienen incertidumbre (± indicado) y habría que validarlas fuera.", ""]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
