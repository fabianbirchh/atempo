"""Figures for the paper, in English, drawn only from the aggregated reports in reports/.

    python paper/make_figures.py      → paper/fig_timely_thresholds.png

Uses reports/umbrales_a_tiempo_proact.json (per-patient timely-alert curves on the test set).
No patient-level data is needed.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RED, AMBER, GREY = "#A6322D", "#D97706", "#6B7280"


def timely_thresholds() -> Path:
    d = json.loads((ROOT / "reports" / "umbrales_a_tiempo_proact.json").read_text())
    red = pd.DataFrame(d["curva_rojo_prueba"])
    amb = pd.DataFrame(d["curva_amarillo_prueba"])
    cur_red, cur_amb = d["actual"]["rojo"], d["actual"]["amarillo"]

    def at(df, u):
        return df.iloc[(df["umbral"] - u).abs().argmin()]

    plt.rcParams.update({"font.family": "serif", "font.size": 9})
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.7))

    # Left: % of patients warned in time, by threshold
    for df, col, lab in [(red, RED, "Red only (window ≤ 3 m)"), (amb, AMBER, "Red or amber (window ≤ 6 m)")]:
        ax[0].plot(df["umbral"] * 100, df["a_tiempo_%"], color=col, lw=1.6, label=lab)
        ax[0].plot(df["umbral"] * 100, df["detecta_%"], color=col, lw=1, ls=":")
    for df, u, col in [(red, cur_red, RED), (amb, cur_amb, AMBER)]:
        p = at(df, u)
        ax[0].scatter([u * 100], [p["a_tiempo_%"]], color=col, s=22, zorder=3)
        ax[0].annotate(f"{p['a_tiempo_%']:.0f}%", (u * 100, p["a_tiempo_%"]), xytext=(4, 4),
                       textcoords="offset points", fontsize=8, color=col)
    ax[0].axvline(cur_red * 100, color=GREY, lw=0.6, ls="--")
    ax[0].axvline(cur_amb * 100, color=GREY, lw=0.6, ls="--")
    ax[0].set(xlabel="Threshold on 6-month feeding-tube risk (%)", ylabel="Patients who needed a tube (%)",
              ylim=(30, 100))
    ax[0].legend(fontsize=7, frameon=False, loc="lower left")
    ax[0].text(0.98, 0.98, "solid: timely (FVC ≥ 50%)\ndotted: ≥ 1 month ahead", transform=ax[0].transAxes,
               ha="right", va="top", fontsize=7, color=GREY)

    # Right: what is gained against what it costs
    for df, col in [(red, RED), (amb, AMBER)]:
        ax[1].plot(df["avisos_por_sonda"], df["a_tiempo_%"], color=col, lw=1.6)
    for df, u, col, txt in [(red, cur_red, RED, "red 20%"), (amb, cur_amb, AMBER, "amber 10%")]:
        p = at(df, u)
        ax[1].scatter([p["avisos_por_sonda"]], [p["a_tiempo_%"]], color=col, s=22, zorder=3)
        ax[1].annotate(txt, (p["avisos_por_sonda"], p["a_tiempo_%"]), xytext=(5, -10),
                       textcoords="offset points", fontsize=8, color=col)
    ax[1].set(xlabel="Alerted patients per feeding tube", ylabel="Patients warned in time (%)")

    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = Path(__file__).parent / "fig_timely_thresholds.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    return out


EFFECT_LABELS = {   # clinically meaningful change → English label
    "bulbar": "Bulbar subscore 3 points lower",
    "q3": "Swallowing (item 3) 1 point lower",
    "months_since_onset": "1 more year since onset",
    "fvc_last": "FVC 10 points lower",
    "bulbar_onset": "Bulbar onset (vs spinal)",
    "age": "10 years older",
    "weight_loss_pct": "5% more weight lost",
    "dfs": "ΔFS 0.5 points/month faster",
    "creatinine": "Creatinine 20 µmol/L lower",
    "dyspnea": "Dyspnoea (item 10) 1 point lower",
    "male": "Male (vs female)",
    "kings_regions": "1 more King's region",
    "chloride": "Chloride 3 mmol/L lower",
    "gross": "Gross motor 3 points lower",
    "orthopnea": "Orthopnoea (item 11) 1 point lower",
}
HIDDEN = {"old_scale"}   # adjustment for the data source, never shown to clinicians
TOP = 8


def clinical_effects() -> Path:
    d = json.loads((ROOT / "reports" / "efectos_clinicos_proact.json").read_text())
    plt.rcParams.update({"font.family": "serif", "font.size": 8.5})
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharex=True)
    for ax, ev, title, col in [(axes[0], "N", "Feeding tube", RED), (axes[1], "R", "NIV", "#1D4ED8")]:
        rows = [r for r in d[ev] if r["variable"] not in HIDDEN][:TOP]   # already sorted by weight
        rows = rows[::-1]
        for i, r in enumerate(rows):
            lo, hi = (float(x) for x in r["IC95"].split("-"))
            ax.plot([lo, hi], [i, i], color=col, lw=1.2)
            ax.scatter([r["multiplica_riesgo"]], [i], color=col, s=16, zorder=3)
        ax.set_yticks(range(len(rows)))
        ax.set_yticklabels([EFFECT_LABELS.get(r["variable"], r["variable"]) for r in rows])
        ax.axvline(1, color=GREY, lw=0.7, ls="--")
        ax.set_xscale("log")
        ax.set_xticks([0.8, 1, 1.5, 2])
        ax.set_xticklabels(["0.8", "1", "1.5", "2"]); ax.minorticks_off()
        ax.set_title(title, fontsize=9)
        ax.set_xlabel("Hazard ratio (95% CI)")
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = Path(__file__).parent / "fig_clinical_effects.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    return out


if __name__ == "__main__":
    print(timely_thresholds())
    print(clinical_effects())
