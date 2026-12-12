"""
Análisis del modelo final para la presentación: umbral por relación de daños, calibración,
curva de decisión, efectos de las variables y curvas de efecto. Solo cifras agregadas.

    python tools/analyze_model.py --version v5 --data raw
    python tools/analyze_model.py --data synthetic            # modelo activo

Escribe reports/modelo_final_<etiqueta>.md y reports/figures/final_*.png
(etiqueta = "proact" para datos reales: el nombre no lleva "raw" para poder subirlo).
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
warnings.filterwarnings("ignore")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from pegasus import config, evaluate as E, features as F, models as M, registry, retrain  # noqa: E402

COL = {"N": "#2563eb", "R": "#dc2626", "base": "#9ca3af", "all": "#f59e0b"}
EV_NAME = {"N": "Sonda (gastrostomía)", "R": "VNI"}
HARM_RATIOS = (2, 3, 4, 6, 9)


def harm_tables(test, p) -> dict:
    out = {}
    for ev in ["N", "R"]:
        rows = []
        for r in HARM_RATIOS:
            u = config.threshold_from_harm(r)
            m = E.threshold_metrics(test, p[f"p_{ev}_6m"], ev, 6, u)
            m["beneficio_neto"] = float(E.decision_curve(test, p[f"p_{ev}_6m"], ev, 6, [u])["modelo"].iloc[0])
            rows.append({"relacion_danos": r, **m})
        out[ev] = pd.DataFrame(rows)
    return out


SUBGROUPS = {
    "Mujeres": lambda d: d["male"] == 0, "Hombres": lambda d: d["male"] == 1,
    "< 65 años": lambda d: d["age"] < 65, "≥ 65 años": lambda d: d["age"] >= 65,
    "Inicio bulbar": lambda d: d["bulbar_onset"] == 1, "Inicio espinal": lambda d: d["bulbar_onset"] == 0,
}


def subgroup_table(test, p, thr) -> pd.DataFrame:
    """#30 · Equidad: discriminación, calibración y sensibilidad por subgrupo (prueba)."""
    rows = []
    for name, f in [("Todos", lambda d: d["subject_id"].notna())] + list(SUBGROUPS.items()):
        k = f(test).fillna(False).to_numpy()
        d, q = test[k], p[k]
        r = {"subgrupo": name, "pacientes": d["subject_id"].nunique()}
        for ev in ["N", "R"]:
            try:
                r[f"C_{ev}"] = E.c_index(d, q[f"p_{ev}_6m"], ev)
                m, t, st = E._ts(d, ev)
                r[f"predicho_{ev}_6m"] = float(np.asarray(q[f"p_{ev}_6m"])[m.to_numpy()].mean())
                r[f"observado_{ev}_6m"] = E.aalen_johansen(t, st, 6 * config.DAYS_PER_MONTH, 1)
            except Exception:  # subgrupo sin eventos
                r[f"C_{ev}"] = np.nan
        r["sensibilidad_N"] = E.threshold_metrics(d, q["p_N_6m"], "N", 6, thr)["sensibilidad"]
        rows.append(r)
    return pd.DataFrame(rows)


def fig_calibration(test, p, path):
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2))
    for ax, ev in zip(axes, ["N", "R"]):
        cal = E.calibration_table(test, p[f"p_{ev}_6m"], ev, 6)
        lim = max(cal["predicho"].max(), cal["observado"].max()) * 1.08
        ax.plot([0, lim], [0, lim], ls="--", c=COL["base"], lw=1, label="Calibración perfecta")
        ax.plot(cal["predicho"], cal["observado"], "o-", c=COL[ev], label="Atempo (deciles)")
        ax.set(xlim=(0, lim), ylim=(0, lim), xlabel="Riesgo predicho a 6 meses",
               ylabel="Riesgo observado (Aalen-Johansen)", title=EV_NAME[ev])
        ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
        ax.legend(frameon=False, fontsize=8)
    fig.suptitle("¿Cuando dice X %, pasa en un X %? (pacientes de prueba)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def fig_decision(test, p, harm, path):
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.2))
    for ax, ev in zip(axes, ["N", "R"]):
        dc = E.decision_curve(test, p[f"p_{ev}_6m"], ev, 6, np.arange(0.05, 0.51, 0.01))
        ax.plot(dc["umbral"], dc["modelo"], c=COL[ev], lw=2, label="Usar Atempo")
        ax.plot(dc["umbral"], dc["todos"], c=COL["all"], lw=1.2, label="Plantearla a todos")
        ax.axhline(0, c=COL["base"], lw=1.2, label="A nadie")
        u = config.threshold_from_harm(harm)
        ax.axvline(u, c="black", ls=":", lw=1)
        top = max(dc["modelo"].max(), dc["todos"].max(), 0.01)
        ax.set(xlabel="Umbral de riesgo (= 1 / (1 + relación de daños))", ylabel="Beneficio neto",
               title=EV_NAME[ev], ylim=(-0.35 * top, 1.3 * top))
        ax.text(u, 1.18 * top, f" {harm:g}:1 → {u:.0%}", fontsize=8)
        ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
        ax.legend(frameon=False, fontsize=8)
    fig.suptitle("Curva de decisión a 6 meses: ¿es mejor usar el modelo?", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def fig_forest(summary: pd.DataFrame, path):
    s = summary[~summary["variable"].str.contains("__")].copy()   # sin términos curvos/interacciones
    s = s.sort_values(["evento", "HR_por_DE"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 0.32 * max(len(s[s.evento == "N"]), len(s[s.evento == "R"])) + 1.6))
    for ax, ev in zip(axes, ["N", "R"]):
        d = s[s["evento"] == ev]
        y = np.arange(len(d))
        ax.axvline(1, c=COL["base"], lw=1)
        ax.scatter(d["HR_por_DE"], y, c=COL[ev], zorder=3)
        ax.set_yticks(y, d["descripcion"], fontsize=8)
        ax.set_xscale("log")
        ax.set(title=EV_NAME[ev], xlabel="Hazard ratio por 1 desviación estándar (>1 = más riesgo)")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def effect_curve(model: M.CauseSpecificCox, ref: pd.DataFrame, var: str, ev: str, grid: np.ndarray):
    """Riesgo relativo (frente al valor mediano) al mover `var`, con el resto en la mediana."""
    sub = model.n_ if ev == "N" else model.r_
    if not any(F.base_variable(c) == var for c in sub.selected_[ev]):
        return None
    rows = pd.concat([ref] * len(grid), ignore_index=True)
    rows[var] = grid
    X = sub.prep_.transform(rows)[sub.selected_[ev]]
    lp = X.to_numpy(float) @ sub.models_[ev].params_[sub.selected_[ev]].to_numpy(float)
    mid = lp[len(grid) // 2]
    return np.exp(lp - mid)


def fig_effects(model, train, summary, path):
    """Curvas de efecto de las 2 variables continuas más influyentes de cada evento."""
    ref = train[model.features].median().to_frame().T
    for c in ["has_q5b", "r3"]:
        ref[c] = np.nan
    panels = []
    for ev in ["N", "R"]:
        s = summary[(summary["evento"] == ev) & ~summary["variable"].str.contains("__x__")].copy()
        s["base"] = s["variable"].map(F.base_variable)
        s["fuerza"] = np.abs(np.log(s["HR_por_DE"]))
        s = s[s["base"].map(lambda v: train[v].nunique() > 6 if v in train else False)]
        for v in s.sort_values("fuerza", ascending=False)["base"].drop_duplicates().head(2):
            panels.append((v, ev))
    if not panels:
        return
    fig, axes = plt.subplots(1, len(panels), figsize=(3.3 * len(panels), 3.3), squeeze=False)
    for ax, (var, ev) in zip(axes[0], panels):
        sub = train[train[f"at_risk_{ev}"]]
        lo, hi = sub[var].quantile([0.05, 0.95])
        grid = np.linspace(lo, hi, 41)
        hr = effect_curve(model, ref, var, ev, grid)
        ax.plot(grid, hr, c=COL[ev], lw=2)
        ax.axhline(1, c=COL["base"], lw=1)
        ax.set_yscale("log")
        ax.set(title=EV_NAME[ev], xlabel=F.FEATURE_LABELS.get(var, var), ylabel="Riesgo relativo")
        ax.xaxis.label.set_size(8)
    fig.suptitle("Cómo cambia el riesgo con las variables más influyentes (resto en la mediana)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def bootstrap_ci(model, train, test, p, B: int) -> pd.DataFrame:
    """IC 95 % por remuestreo de pacientes de prueba, para ESTE modelo (sin reentrenar)."""
    from joblib import Parallel, delayed
    from pegasus import experiments as X, models as Mo
    base = Mo.BaselineModel().fit(train)
    p_liz = pd.DataFrame({"p_N_6m": Mo.LizioAFPM().fit(train).predict_p6(test)}, index=test.index)
    preds = {"main": p, "baseline": base.predict_cumulative_incidence(test, [6]), "lizio": p_liz,
             "mainliz": p[["p_N_6m"]].assign(p_N_6m=np.where(p_liz["p_N_6m"].notna(), p["p_N_6m"], np.nan))}
    boot = pd.DataFrame(Parallel(n_jobs=8)(delayed(X.boot_task)(test, preds, s) for s in range(B)))
    ci = X.ci_table(boot, {})
    full = {f"main_c_{ev}": E.c_index(test, p[f"p_{ev}_6m"], ev) for ev in "NR"}
    full.update({f"main_ipa_{ev}": E.scaled_brier(test, p[f"p_{ev}_6m"], ev, 6) for ev in "NR"})
    full.update({f"main_calib_{ev}": E.calibration_slope(test, p[f"p_{ev}_6m"], ev, 6) for ev in "NR"})
    full.update({f"baseline_c_{ev}": E.c_index(test, preds["baseline"][f"p_{ev}_6m"], ev) for ev in "NR"})
    full["lizio_c_N"] = E.c_index(test, p_liz["p_N_6m"], "N")
    full["mainliz_c_N"] = E.c_index(test, preds["mainliz"]["p_N_6m"], "N")
    for ev in "NR":
        full[f"diff_base_c_{ev}"] = full[f"main_c_{ev}"] - full[f"baseline_c_{ev}"]
    full["diff_lizio_c_N"] = full["mainliz_c_N"] - full["lizio_c_N"]
    ci["valor"] = ci["metrica"].map(full)
    return ci


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default=None, help="versión en models/ (por defecto, la activa)")
    ap.add_argument("--data", default="raw", choices=["raw", "synthetic"])
    ap.add_argument("--boot", type=int, default=200, help="remuestreos por paciente para los IC")
    args = ap.parse_args()
    version = args.version or registry.active_version()
    model, metrics, meta = registry.load_version(version)
    tag = "proact" if args.data == "raw" else args.data
    harm = metrics.get("harm_ratio", config.HARM_RATIO)

    lm = retrain.landmarks_for_source(args.data)
    train, test = F.patient_split(lm)
    p = model.predict_cumulative_incidence(test)
    fig_dir = ROOT / "reports" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    figs = {k: fig_dir / f"final_{k}_{tag}.png" for k in ["calibracion", "decision", "efectos_hr", "curvas"]}
    fig_calibration(test, p, figs["calibracion"])
    fig_decision(test, p, harm, figs["decision"])
    summary = model.summary()
    fig_forest(summary, figs["efectos_hr"])
    fig_effects(model, train, summary, figs["curvas"])
    ht = harm_tables(test, p)

    ci = bootstrap_ci(model, train, test, p, args.boot)
    rel = lambda f: f.relative_to(ROOT / "reports").as_posix()
    L = [f"# Modelo final Atempo · {version} · datos: {'PRO-ACT' if args.data == 'raw' else args.data}", "",
         f"Opciones del modelo: {', '.join(k for k, v in getattr(model, 'spec', {}).items() if v) or 'E0'} · "
         f"penalización {model.penalizer} · pacientes de prueba: {test['subject_id'].nunique()}.", "",
         "## Discriminación y calibración (prueba)", "", retrain.results_table(metrics).round(3).to_markdown(index=False), ""]
    if len(ci):
        L += ["### Intervalos de confianza 95 % (bootstrap por paciente)", "", ci.round(3).to_markdown(index=False), ""]
    L += [f"![Calibración]({rel(figs['calibracion'])})", "",
          f"## Nivel de alerta: relación de daños (por defecto {harm:g}:1 → umbral {config.threshold_from_harm(harm):.0%})", "",
          "*Llegar tarde a la gastrostomía es N veces peor que plantearla antes de tiempo* → umbral = 1 / (1 + N).", ""]
    for ev in ["N", "R"]:
        L += [f"### {EV_NAME[ev]} a 6 meses", "", ht[ev].round(3).to_markdown(index=False), ""]
    L += [f"![Curva de decisión]({rel(figs['decision'])})", "",
          "## Equidad: ¿funciona igual en todos? (#30)", "",
          "C-index, riesgo medio predicho frente a observado a 6 meses (Aalen-Johansen) y sensibilidad del nivel de alerta "
          "por subgrupo. Si un subgrupo va claramente peor, se dice en la app (nivel de confianza).", "",
          subgroup_table(test, p, config.threshold_from_harm(harm)).round(3).to_markdown(index=False), "",
          "## Qué ha aprendido el modelo", "",
          summary[["evento", "descripcion", "HR", "HR_IC95_inf", "HR_IC95_sup", "HR_por_DE"]].round(3)
          .to_markdown(index=False), "",
          f"![Efectos]({rel(figs['efectos_hr'])})", "", f"![Curvas de efecto]({rel(figs['curvas'])})", ""]
    out = ROOT / "reports" / f"modelo_final_{tag}.md"
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L[:12]))
    print(f"▶ {out.relative_to(ROOT)} · figuras en reports/figures/final_*_{tag}.png")


if __name__ == "__main__":
    main()
