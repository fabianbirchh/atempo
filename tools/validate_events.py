"""
#32 · Validar los eventos que deducimos de la escala con las fechas REALES de PRO-ACT.

PRO-ACT no tiene una tabla de procedimientos, pero la de acontecimientos adversos registra
la gastrostomía ("Gastrostomy", "Gastrostomy tube insertion"…) y el fallo respiratorio con
su fecha. Con eso respondemos al mentor:

  1. ¿Nuestra regla (ítem 3 ≤ 1 o ítem 5b) detecta a quien recibió la gastrostomía? ¿Antes o después?
  2. ¿Con qué FVC se puso la gastrostomía? (guías: mejor con FVC > 50 %) → ¿se llegó tarde?
  3. ¿Cómo tragaba el paciente cuando se la pusieron? → "decisión" frente a "necesidad".
  4. Lo mismo para la respiración: ítem 12 ≤ 3 frente al fallo respiratorio registrado.

    python tools/validate_events.py            # escribe reports/validacion_eventos.md (solo agregados)

Solo cifras agregadas: el informe se puede compartir.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from pegasus import config, events, load  # noqa: E402

DPM = config.DAYS_PER_MONTH
PEG_TERMS = {"gastrostomy", "gastrostomy tube insertion", "percutaneous endoscopic gastrostomy",
             "feeding tube insertion"}
RESP_TERMS = {"respiratory failure", "acute respiratory failure", "chronic respiratory failure",
              "hypoxic respiratory failure", "hypercapnic respiratory failure", "ventilatory failure",
              "hypoventilation", "mechanical ventilation", "tracheostomy"}
NEAR_DAYS = 45   # misma visita: ±1,5 meses (las visitas son mensuales o trimestrales)


def ae_first_day(ae: pd.DataFrame, terms: set[str]) -> pd.Series:
    t1 = ae["Lowest_Level_Term"].astype(str).str.strip().str.lower()
    t2 = ae["Preferred_Term"].astype(str).str.strip().str.lower()
    m = t1.isin(terms) | t2.isin(terms)
    d = pd.to_numeric(ae.loc[m, "Start_Date_Delta"], errors="coerce")
    return d.groupby(ae.loc[m, "subject_id"]).min().dropna()


def last_value_before(series_df: pd.DataFrame, col: str, day: pd.Series, max_age: float) -> pd.Series:
    """Último valor de `col` con día ∈ [day − max_age, day] para cada paciente de `day`."""
    out = {}
    g = dict(tuple(series_df.dropna(subset=[col]).groupby("subject_id")))
    for sid, d in day.items():
        x = g.get(sid)
        if x is None:
            continue
        x = x[(x["day"] <= d) & (x["day"] >= d - max_age)]
        if len(x):
            out[sid] = x.sort_values("day")[col].iloc[-1]
    return pd.Series(out, dtype=float)


def timing_table(our_day: pd.Series, real_day: pd.Series) -> dict:
    """Cuándo lo detecta la escala respecto a la fecha real (meses; negativo = antes)."""
    both = pd.concat([our_day.rename("ours"), real_day.rename("real")], axis=1).dropna(subset=["real"])
    n = len(both)
    det = both["ours"].notna()
    diff = (both.loc[det, "ours"] - both.loc[det, "real"]) / DPM
    return {
        "pacientes": n,
        "detectado_alguna_vez_%": 100 * det.mean() if n else np.nan,
        "antes_%": 100 * (diff < -NEAR_DAYS / DPM).sum() / n if n else np.nan,
        "misma_visita_%": 100 * (diff.abs() <= NEAR_DAYS / DPM).sum() / n if n else np.nan,
        "despues_%": 100 * (diff > NEAR_DAYS / DPM).sum() / n if n else np.nan,
        "no_detectado_%": 100 * (~det).sum() / n if n else np.nan,
        "diferencia_mediana_meses": float(diff.median()) if len(diff) else np.nan,
        "diferencia_p25_meses": float(diff.quantile(0.25)) if len(diff) else np.nan,
        "diferencia_p75_meses": float(diff.quantile(0.75)) if len(diff) else np.nan,
    }


def main() -> None:
    data_dir = ROOT / "data" / "raw"
    d = load.load_all(data_dir)
    ev = events.build_event_table(d["alsfrs"], d["fvc"], d["patients"], d["weight"]).set_index("subject_id")
    ae = load.load_table("adverseevents", data_dir) if "adverseevents" in config.FILES else \
        pd.read_csv(next(data_dir.glob("*ADVERSE*")), low_memory=False)
    ae = ae.rename(columns={c: "subject_id" for c in ae.columns if c.lower() == "subject_id"})
    a = d["alsfrs"]
    first = a.groupby("subject_id")["day"].min()
    last = a.groupby("subject_id")["day"].max()

    lines = ["# Validación de los eventos con fechas reales de PRO-ACT (#32)", "",
             "Fechas reales tomadas de la tabla de acontecimientos adversos. Solo pacientes con escala "
             f"ALSFRS y con el procedimiento **después de su primera visita** y como mucho {NEAR_DAYS} días "
             "después de la última (si no, no podríamos haberlo visto). Diferencias en meses; negativo = "
             f"nuestra regla lo detecta antes. «Misma visita» = ±{NEAR_DAYS} días. Solo cifras agregadas.", ""]

    # ── Nutrición ─────────────────────────────────────────────────────
    peg = ae_first_day(ae, PEG_TERMS)
    peg = peg[peg.index.isin(first.index)]
    baseline_peg = (peg <= first.reindex(peg.index)).sum()
    peg = peg[(peg > first.reindex(peg.index)) & (peg <= last.reindex(peg.index) + NEAR_DAYS)]
    t_n = timing_table(ev["N_day"].reindex(peg.index), peg)
    t_nneed = timing_table(ev["Nneed_day"].reindex(peg.index), peg) if "Nneed_day" in ev else None

    fvc = d["fvc"][["subject_id", "day", "fvc_pct"]]
    fvc_at_peg = last_value_before(fvc, "fvc_pct", peg, 120)
    q3_at_peg = last_value_before(a[["subject_id", "day", "q3"]], "q3", peg, 120)
    n_day = ev["N_day"].dropna()
    n_day = n_day[n_day > first.reindex(n_day.index)]
    fvc_at_n = last_value_before(fvc, "fvc_pct", n_day, 120)

    lines += ["## 1 · Gastrostomía (N)", "",
              f"Pacientes con gastrostomía registrada: **{len(peg) + int(baseline_peg)}** "
              f"({int(baseline_peg)} ya la llevaban al entrar; **{len(peg)}** se la pusieron durante el seguimiento).", "",
              "### ¿Cuándo la detecta nuestra regla (ítem 3 ≤ 1 o ítem 5b)?", "",
              pd.DataFrame([t_n]).round(1).to_markdown(index=False), ""]
    if t_nneed:
        lines += ["Con el evento de *necesidad* (pérdida de peso ≥ 10 %), como comparación:", "",
                  pd.DataFrame([t_nneed]).round(1).to_markdown(index=False), ""]
    q3c = q3_at_peg.round().value_counts().sort_index()
    lines += ["### ¿Cómo tragaban cuando se la pusieron? (ítem 3 en la última visita ≤ 4 meses antes)", "",
              pd.DataFrame({"ítem 3": q3c.index.astype(int), "pacientes": q3c.values,
                            "%": (100 * q3c / q3c.sum()).round(1).values}).to_markdown(index=False), "",
              f"- Con el ítem 3 ≥ 2 (aún comían por boca, con dificultad): **{100 * (q3_at_peg >= 2).mean():.0f} %**. "
              "La gastrostomía se decide **antes** de que la deglución llegue a ≤ 1; nuestra regla la capta igualmente "
              "porque en la visita siguiente el paciente pasa a responder el ítem 5b (versión «con gastrostomía»). "
              "Es decir: nuestro evento N mide sobre todo **el momento en que se hizo la gastrostomía** (la decisión), "
              "con un desfase típico de una visita.", "",
              "### ¿Con qué FVC? (guías: mejor con FVC > 50 %)", "",
              f"- FVC en los 4 meses previos a la gastrostomía real: mediana **{fvc_at_peg.median():.0f} %** "
              f"(n = {len(fvc_at_peg)}); con FVC < 50 %: **{100 * (fvc_at_peg < 50).mean():.0f} %** → llegaron tarde según las guías.",
              f"- FVC cuando nuestra regla detecta N (n = {len(fvc_at_n)}): mediana **{fvc_at_n.median():.0f} %**; "
              f"con FVC < 50 %: **{100 * (fvc_at_n < 50).mean():.0f} %**.", ""]

    # ── Respiración ───────────────────────────────────────────────────
    rf = ae_first_day(ae, RESP_TERMS)
    rf = rf[rf.index.isin(first.index)]
    rf = rf[(rf > first.reindex(rf.index)) & (rf <= last.reindex(rf.index) + NEAR_DAYS)]
    definable = ev["R_definable"].astype(bool).reindex(rf.index).fillna(False)
    t_r = timing_table(ev["R_day"].reindex(rf.index[definable]), rf[definable])
    fvc_at_rf = last_value_before(fvc, "fvc_pct", rf, 120)
    lines += ["## 2 · Respiración (R)", "",
              f"Pacientes con fallo respiratorio, hipoventilación, ventilación mecánica o traqueostomía "
              f"registrados durante el seguimiento: **{len(rf)}** (con escala revisada, donde R es definible: "
              f"**{int(definable.sum())}**).", "",
              "### ¿Cuándo lo detecta nuestra regla (ítem 12 ≤ 3)?", "",
              pd.DataFrame([t_r]).round(1).to_markdown(index=False), "",
              f"- FVC en los 4 meses previos: mediana **{fvc_at_rf.median():.0f} %** (n = {len(fvc_at_rf)}).", ""]

    # ── Lectura ───────────────────────────────────────────────────────
    lines += ["## 3 · Qué significa", "",
              "- **Detección:** qué parte de las gastrostomías reales recoge la escala y con qué desfase. "
              "Un desfase negativo significa que la escala marca la *necesidad* antes de que se haga el procedimiento.",
              "- **Decisión frente a necesidad:** casi todas las gastrostomías se hicieron con el ítem 3 ≥ 2, así que el "
              "evento N refleja la decisión clínica real (que suele llegar antes de la incapacidad total para tragar). "
              "Es lo que queremos predecir: cuándo se va a plantear de verdad, para planificarlo a tiempo.",
              "- **Llegar tarde:** el porcentaje de gastrostomías con FVC < 50 % es justo el problema que PEGasus quiere reducir.",
              "- **Limitaciones:** los acontecimientos adversos solo se registran durante el ensayo y no todos los ensayos "
              "los codifican igual; una gastrostomía no registrada no significa que no ocurriera.", ""]
    out = ROOT / "reports" / "validacion_eventos.md"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\n▶ {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
