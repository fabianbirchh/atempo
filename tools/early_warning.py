"""
«¿Cuánto antes habría avisado?» · simulación retrospectiva en los pacientes de PRUEBA.

Recorremos la historia real de cada paciente de prueba (que el modelo no ha visto), visita a visita,
como si Atempo hubiera estado en la consulta: en cada visita el modelo solo ve el pasado. Anotamos
la primera visita en la que el nivel de alerta se habría puesto en rojo (riesgo de sonda a 6 meses ≥ umbral)
y lo comparamos con lo que pasó de verdad:

  A · gastrostomía REAL (fecha de la tabla de acontecimientos adversos de PRO-ACT)
  B · evento N de nuestra regla (ítem 3 ≤ 1 o ítem 5b): muchos más pacientes

Preguntas: ¿con cuánta antelación avisa? ¿Qué FVC tenía el paciente en el aviso frente a cuando se
hizo de verdad? De los que llegaron tarde (FVC < 50 %), ¿cuántos habrían tenido un aviso con FVC ≥ 50 %?
Y el coste: ¿cuántos avisos acaban en sonda en 12 meses?

    python tools/early_warning.py --version v5            # modelo del registro
    python tools/early_warning.py --model ruta/model.joblib

Escribe reports/aviso_temprano_<etiqueta>.md y reports/figures/aviso_temprano_<etiqueta>.png.
Solo cifras agregadas.
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
warnings.filterwarnings("ignore")

import joblib  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from pegasus import config, features as F, load, registry, retrain  # noqa: E402
from validate_events import NEAR_DAYS, PEG_TERMS, ae_first_day, last_value_before  # noqa: E402

DPM = config.DAYS_PER_MONTH
HARM_RATIOS = (2, 3, 4, 6, 9)
MIN_LEAD_MONTHS = 1.0     # un aviso sirve si llega al menos 1 mes antes
FVC_SAFE = 50.0           # guías: gastrostomía mejor con FVC > 50 %
BOOT = 1000


def first_alerts(rows: pd.DataFrame, ref_day: pd.Series, thr: float) -> pd.DataFrame:
    """Para cada paciente con fecha de referencia: primera visita (antes de esa fecha) con p ≥ umbral."""
    r = rows[rows["subject_id"].isin(ref_day.index)].copy()
    r["ref"] = r["subject_id"].map(ref_day)
    r = r[r["day"] < r["ref"]]
    seen = r.groupby("subject_id")["day"].min()
    al = r[r["p"] >= thr].sort_values("day").groupby("subject_id").first()
    out = pd.DataFrame({"ref": ref_day.reindex(seen.index)})
    out["alert_day"] = al["day"]
    out["fvc_alert"] = al["fvc_last"]
    out["lead"] = (out["ref"] - out["alert_day"]) / DPM
    out["useful"] = out["lead"] >= MIN_LEAD_MONTHS
    return out


def summarize(a: pd.DataFrame, fvc_ref: pd.Series) -> dict:
    a = a.copy()
    a["fvc_ref"] = fvc_ref.reindex(a.index)
    late = a["fvc_ref"] < FVC_SAFE
    rescued = late & a["useful"] & (a["fvc_alert"] >= FVC_SAFE)
    ok = a["useful"]
    return {
        "pacientes": len(a),
        "aviso_util_%": 100 * ok.mean(),
        "antelacion_mediana_meses": a.loc[ok, "lead"].median(),
        "antelacion_p25": a.loc[ok, "lead"].quantile(0.25),
        "antelacion_p75": a.loc[ok, "lead"].quantile(0.75),
        "FVC_en_el_aviso": a.loc[ok, "fvc_alert"].median(),
        "FVC_en_la_realidad": a["fvc_ref"].median(),
        "tarde_en_la_realidad_%": 100 * late[a["fvc_ref"].notna()].mean(),
        "de_los_tarde_aviso_con_FVC>=50_%": 100 * rescued[late].mean() if late.any() else np.nan,
    }


def boot_ci(a: pd.DataFrame, fvc_ref: pd.Series, key: str, seed: int = 0) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    idx = a.index.to_numpy()
    vals = []
    for _ in range(BOOT):
        s = rng.choice(idx, len(idx), replace=True)
        b = a.loc[s].reset_index(drop=True)
        b.index = pd.RangeIndex(len(b))
        fr = fvc_ref.reindex(s).reset_index(drop=True)
        vals.append(summarize(b, fr)[key])
    v = np.array(vals, float)
    return float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))


def alarm_cost(rows: pd.DataFrame, test: pd.DataFrame, thr: float) -> dict:
    """De cada aviso (primer rojo de cada paciente), ¿cuántos acaban en sonda en 12 meses?"""
    al = rows[rows["p"] >= thr].sort_values("day").groupby("subject_id").first()
    pat = test.groupby("subject_id").agg(N_day=("N_day", "first"), last_day=("last_day", "first"),
                                         death_day=("death_day", "first"))
    al = al[["day"]].join(pat)
    h = 12 * DPM
    ev12 = al["N_day"].notna() & (al["N_day"] - al["day"] <= h)
    known = ev12 | (al["last_day"] - al["day"] >= h) | (al["death_day"] - al["day"] <= h)
    died = ~ev12 & al["death_day"].notna() & (al["death_day"] - al["day"] <= h)
    n_pat = test["subject_id"].nunique()
    return {"pacientes_con_algun_aviso_%": 100 * len(al) / n_pat,
            "avisos_evaluables": int(known.sum()),
            "acaban_en_sonda_12m_%": 100 * ev12[known].mean(),
            "fallecen_sin_sonda_12m_%": 100 * died[known].mean()}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default=None)
    ap.add_argument("--model", default=None, help="ruta a un .joblib (en vez de una versión del registro)")
    ap.add_argument("--data", default="raw", choices=["raw", "synthetic"])
    args = ap.parse_args()
    if args.model:
        model, metrics, label = joblib.load(args.model), {}, Path(args.model).stem
    else:
        v = args.version or registry.active_version()
        model, metrics, _ = registry.load_version(v)
        label = v
    tag = "proact" if args.data == "raw" else args.data
    harm = metrics.get("harm_ratio", config.HARM_RATIO)
    thr = config.threshold_from_harm(harm)

    lm = retrain.landmarks_for_source(args.data)
    _, test = F.patient_split(lm)
    rows = test[test["at_risk_N"].astype(bool)].copy()
    rows["p"] = model.predict_cumulative_incidence(rows)["p_N_6m"].to_numpy()
    first = test.groupby("subject_id")["day"].min()
    last = test.groupby("subject_id")["last_day"].first()

    data_dir = ROOT / "data" / args.data
    fvc = load.load_all(data_dir)["fvc"][["subject_id", "day", "fvc_pct"]]
    cohorts = {}
    # A · gastrostomía real
    ae_path = next(data_dir.glob("*ADVERSE*"), None)
    if ae_path is not None:
        ae = pd.read_csv(ae_path, low_memory=False)
        peg = ae_first_day(ae, PEG_TERMS)
        peg = peg[peg.index.isin(first.index)]
        peg = peg[(peg > first.reindex(peg.index)) & (peg <= last.reindex(peg.index) + NEAR_DAYS)]
        cohorts["A · gastrostomía real"] = peg
    # B · evento N de la regla
    nd = test.groupby("subject_id").agg(N_day=("N_day", "first"), base=("N_at_baseline", "first"))
    nd = nd[nd["N_day"].notna() & ~nd["base"].astype(bool)]["N_day"]
    cohorts["B · evento N (regla)"] = nd[nd > first.reindex(nd.index)]

    L = [f"# ¿Cuánto antes habría avisado Atempo? · modelo {label} · {'PRO-ACT' if tag == 'proact' else tag}", "",
         "Simulación retrospectiva en los **pacientes de prueba** (el modelo no los ha visto). En cada visita el modelo "
         "solo usa el pasado. **Aviso** = primera visita con riesgo de sonda a 6 meses ≥ umbral; **útil** si llega "
         f"≥ {MIN_LEAD_MONTHS:g} mes antes del evento. «Tarde» = FVC < {FVC_SAFE:.0f} % en los 4 meses previos al evento "
         f"(guías). Umbral por relación de daños {harm:g}:1 → **{thr:.0%}**. IC 95 % por bootstrap de pacientes. "
         "Solo cifras agregadas.", ""]
    headline = {}
    figdata = {}
    for name, ref in cohorts.items():
        fvc_ref = last_value_before(fvc, "fvc_pct", ref, 120)
        a = first_alerts(rows, ref, thr)
        s = summarize(a, fvc_ref)
        ci_u = boot_ci(a, fvc_ref, "aviso_util_%")
        ci_r = boot_ci(a, fvc_ref, "de_los_tarde_aviso_con_FVC>=50_%")
        headline[name] = (s, ci_u, ci_r)
        figdata[name] = (a, fvc_ref)
        by_ratio = []
        for r in HARM_RATIOS:
            sr = summarize(first_alerts(rows, ref, config.threshold_from_harm(r)), fvc_ref)
            by_ratio.append({"relacion_danos": r, "umbral": config.threshold_from_harm(r), **sr})
        L += [f"## {name} · {s['pacientes']} pacientes", "",
              f"- Aviso útil (≥ {MIN_LEAD_MONTHS:g} mes antes): **{s['aviso_util_%']:.0f} %** "
              f"(IC 95 % {ci_u[0]:.0f}-{ci_u[1]:.0f} %), con una antelación mediana de "
              f"**{s['antelacion_mediana_meses']:.1f} meses** (p25-p75: {s['antelacion_p25']:.1f}-{s['antelacion_p75']:.1f}).",
              f"- FVC mediana en el aviso: **{s['FVC_en_el_aviso']:.0f} %** · cuando ocurrió de verdad: "
              f"**{s['FVC_en_la_realidad']:.0f} %**.",
              f"- En la realidad llegaron tarde (FVC < 50 %) el **{s['tarde_en_la_realidad_%']:.0f} %**. De ellos, "
              f"Atempo habría avisado con FVC ≥ 50 % al **{s['de_los_tarde_aviso_con_FVC>=50_%']:.0f} %** "
              f"(IC 95 % {ci_r[0]:.0f}-{ci_r[1]:.0f} %).", "",
              "Con otras relaciones de daños:", "",
              pd.DataFrame(by_ratio).round(2).to_markdown(index=False), ""]
    cost = pd.DataFrame([{"relacion_danos": r, "umbral": config.threshold_from_harm(r),
                          **alarm_cost(rows, test, config.threshold_from_harm(r))} for r in HARM_RATIOS])
    L += ["## El coste: ¿cuántos avisos acaban en sonda?", "",
          "Primer aviso de cada paciente de prueba; evaluable si en los 12 meses siguientes tuvo el evento N, "
          "falleció o siguió en seguimiento.", "", cost.round(2).to_markdown(index=False), "",
          "## Cómo leerlo", "",
          "- Es una **simulación con datos de ensayos clínicos**, no un estudio de impacto: no sabemos si el equipo "
          "habría actuado con el aviso. Sí muestra que la información para adelantar la conversación estaba en los datos.",
          "- La FVC del aviso es la última medida en esa visita (o antes); la de la realidad, la última en los 4 meses "
          "previos al evento.",
          "- Un aviso que no acaba en sonda en 12 meses no es necesariamente un error: puede acabar después, o el "
          "paciente puede fallecer antes (riesgo competitivo).", ""]

    fig_dir = ROOT / "reports" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    fig_path = fig_dir / f"aviso_temprano_{tag}.png"
    key = "B · evento N (regla)"   # la cohorte grande; la A (fechas reales) se cuenta en el texto
    a, fvc_ref = figdata[key]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4))
    ok = a[a["useful"]]
    data = [fvc_ref.reindex(a.index).dropna(), ok["fvc_alert"].dropna()]
    bp = axes[0].boxplot(data, labels=["Cuando se hizo\n(realidad)", "Aviso de\nAtempo"], widths=0.5,
                         patch_artist=True, showfliers=False)
    for patch, c in zip(bp["boxes"], ["#9ca3af", "#2563eb"]):
        patch.set_facecolor(c)
        patch.set_alpha(0.6)
    axes[0].axhline(FVC_SAFE, c="#dc2626", ls="--", lw=1)
    axes[0].text(2.45, FVC_SAFE + 1, "FVC 50 %\n(guías)", fontsize=8, color="#dc2626", ha="right", va="bottom")
    axes[0].set(ylabel="FVC (% del teórico)", title="FVC: realidad frente a aviso")
    axes[1].hist(ok["lead"].clip(upper=24), bins=np.arange(1, 25, 1), color="#2563eb", alpha=0.75)
    axes[1].axvline(ok["lead"].median(), c="black", ls=":", lw=1)
    axes[1].set(xlabel="Meses de antelación del aviso", ylabel="Pacientes",
                title=f"Antelación (mediana {ok['lead'].median():.1f} meses)")
    fig.suptitle(f"¿Cuánto antes habría avisado Atempo? {len(a)} pacientes de prueba con sonda · umbral {thr:.0%}",
                 fontsize=10.5)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=160)
    plt.close(fig)
    L.insert(4, f"![Aviso temprano](figures/{fig_path.name})\n")

    out = ROOT / "reports" / f"aviso_temprano_{tag}.md"
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    print(f"▶ {out.relative_to(ROOT)} · {fig_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
