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


if __name__ == "__main__":
    print(timely_thresholds())
