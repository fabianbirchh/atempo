"""Validación de lo que enseña la app y aún no se había comprobado (docs/15 M19-M22).

  1. «¿Qué llegará antes, sonda o VNI?» (#21): discriminación y calibración del submodelo.
  2. Explicaciones (#22-#23): fidelidad (¿los 3 factores explican el riesgo?) y estabilidad
     (¿el factor principal es el mismo en los 50 modelos bootstrap?).
  3. Robustez entre épocas (M8): entrenar con la escala revisada y probar en la antigua (y al revés).
  4. Rendimiento según el momento de la enfermedad (meses de seguimiento, estadio de King's, FVC).

Solo escribe cifras AGREGADAS (grupos ≥ 30 pacientes): reports/validacion_modelo_<tag>.md/.json.
Uso: python tools/validate_model.py --version v6 [--data raw]
"""
from __future__ import annotations
import argparse, json, sys, time, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.metrics import roc_auc_score
from pegasus import config, evaluate as E, features as F, insights, registry
from pegasus.experiments import build_dataset, spec_of, _landmarks
from pegasus.models import CauseSpecificCox, _horizon_index

DPM = config.DAYS_PER_MONTH
MIN_PAT = 30
rng = np.random.default_rng(0)


def boot_auc(y, p, B=500):
    y, p = np.asarray(y), np.asarray(p)
    vals = []
    for _ in range(B):
        i = rng.integers(0, len(y), len(y))
        if y[i].min() != y[i].max():
            vals.append(roc_auc_score(y[i], p[i]))
    return float(roc_auc_score(y, p)), float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


# ── 1 · ¿Qué llegará antes? ──────────────────────────────────────────
def r_first(model, test):
    d = test[test["at_risk_first"] & test["status_first"].isin([1, 2, 3])
             & (test["time_first"] <= 12 * DPM)].copy()
    ties = float((d["status_first"] == 3).mean())
    d = d[d["status_first"].isin([1, 2])]
    d["p"] = model.p_r_before_n(d).to_numpy()
    d["y"] = (d["status_first"] == 2).astype(int)
    auc = boot_auc(d["y"], d["p"])
    # El texto de la app: ≥ 60 → «respiración»; ≤ 40 → «deglución»; entre medias → «cualquiera»
    d["texto"] = np.select([d["p"] >= 0.6, d["p"] <= 0.4], ["respiración", "deglución"], "cualquiera")
    cat = d.groupby("texto").agg(visitas=("y", "size"), pacientes=("subject_id", "nunique"),
                                 predicho_R_primero=("p", "mean"), observado_R_primero=("y", "mean"))
    d["dec"] = pd.qcut(d["p"], 5, labels=False, duplicates="drop")
    cal = d.groupby("dec").agg(predicho=("p", "mean"), observado=("y", "mean"), visitas=("y", "size"))
    acierto = float(((d["p"] >= 0.5) == (d["y"] == 1)).mean())
    return {"visitas": int(len(d)), "pacientes": int(d["subject_id"].nunique()),
            "empates_misma_visita_%": round(100 * ties, 1), "R_primero_%": round(100 * d["y"].mean(), 1),
            "AUC": auc, "acierto_%": round(100 * acierto, 1),
            "pendiente_calibracion": float(_slope(d["p"], d["y"])),
            "por_texto": cat.round(3).reset_index().to_dict("records"),
            "por_quintil": cal.round(3).reset_index().to_dict("records")}


def _slope(p, y):
    from sklearn.linear_model import LogisticRegression
    pp = np.clip(np.asarray(p), 1e-4, 1 - 1e-4)
    return LogisticRegression(C=1e6).fit(np.log(pp / (1 - pp)).reshape(-1, 1), y).coef_[0, 0]


# ── 2 · Explicaciones ────────────────────────────────────────────────
def _grouped(contrib: pd.DataFrame) -> pd.DataFrame:
    """Contribuciones por columna → por factor clínico (como enseña la ficha)."""
    base = contrib.T.groupby([F.base_variable(c) for c in contrib.columns]).sum().T
    base = base[[c for c in base.columns if c not in insights.NOT_SHOWN]]   # como la ficha
    return base.T.groupby([insights.group_of(c) for c in base.columns]).sum().T


def contrib_main(sub, df, cause):
    X = sub.prep_.transform(df)
    cols = sub.selected_[cause]
    return _grouped((X[cols] - sub.mean_[cols]) * sub.models_[cause].params_[cols])


def contrib_compact(sub, df, cause):
    cols, beta, mu, _ = sub.compact_[cause]
    X = sub.prep_.transform(df)
    return _grouped(pd.DataFrame((X[cols].to_numpy(float) - mu) * beta, columns=cols, index=df.index))


def explanations(model, test, k=3, n=600):
    ids = rng.choice(test["subject_id"].unique(), size=min(n, test["subject_id"].nunique()), replace=False)
    d = test[test["subject_id"].isin(ids)].groupby("subject_id").sample(1, random_state=0)
    out = {}
    ens = getattr(model, "ensemble_", None) or []
    for ev, sub in [("N", model.n_), ("R", model.r_)]:
        d_ev = d[d[f"at_risk_{ev}"]]
        g = contrib_main(sub, d_ev, ev)
        absg = g.abs()
        order = np.argsort(-absg.to_numpy(), axis=1)
        top1 = absg.columns.to_numpy()[order[:, 0]]
        topk_sum = np.take_along_axis(g.to_numpy(), order[:, :k], axis=1).sum(1)
        total = g.sum(1).to_numpy()
        # Fidelidad: ¿los k factores que se enseñan reproducen el riesgo relativo del paciente?
        r2 = 1 - np.sum((total - topk_sum) ** 2) / np.sum((total - total.mean()) ** 2)
        share = np.take_along_axis(absg.to_numpy(), order[:, :k], axis=1).sum(1) / absg.sum(1).to_numpy()
        sign_ok = float(np.mean(np.sign(topk_sum) == np.sign(total)))
        res = {"pacientes": int(len(d_ev)), "R2_top3_vs_total": round(float(r2), 3),
               "peso_top3_mediana_%": round(100 * float(np.median(share)), 1),
               "mismo_sentido_top3_%": round(100 * sign_ok, 1),
               "factor_principal_%": (pd.Series(top1).value_counts(normalize=True).head(8) * 100).round(1).to_dict()}
        if ens:   # Estabilidad: factor principal en cada modelo bootstrap
            agree, overlap = [], []
            tops_b = []
            for b in ens:
                gb = contrib_compact(b[ev], d_ev, ev).abs()
                ob = np.argsort(-gb.to_numpy(), axis=1)
                tops_b.append((gb.columns.to_numpy()[ob[:, 0]], [set(gb.columns.to_numpy()[r[:k]]) for r in ob]))
            main_k = [set(absg.columns.to_numpy()[r[:k]]) for r in order]
            for i in range(len(d_ev)):
                agree.append(np.mean([t1[i] == top1[i] for t1, _ in tops_b]))
                overlap.append(np.mean([len(tk[i] & main_k[i]) / k for _, tk in tops_b]))
            dom = np.vectorize(lambda g: insights.DOMAIN.get(g, "perfil"))
            agree_dom = np.mean([dom(t1) == dom(top1) for t1, _ in tops_b], axis=0)
            res["mismo_dominio_principal_mediana_%"] = round(100 * float(np.median(agree_dom)), 1)
            res["pacientes_dominio_estable_80_%"] = round(100 * float(np.mean(agree_dom >= 0.8)), 1)
            agree = np.array(agree)
            res.update({"B": len(ens), "mismo_factor_principal_mediana_%": round(100 * float(np.median(agree)), 1),
                        "pacientes_factor_estable_80_%": round(100 * float(np.mean(agree >= 0.8)), 1),
                        "solape_top3_medio_%": round(100 * float(np.mean(overlap)), 1)})
        out[ev] = res
    return out


# ── 3 · Épocas (M8) ──────────────────────────────────────────────────
def _fit_n(train, spec, pen):
    m = CauseSpecificCox(penalizer=pen, spec=spec)
    return m._make({"N": [1], "D": [2]}, exclude={"old_scale"}).fit(train[train["at_risk_N"]], "time_N", "status_N")


def _pat_old(df):
    return df.groupby("subject_id")["old_scale"].mean() > 0.5


def epochs(model, train, test, spec, pen):
    old_tr, old_te = _pat_old(train), _pat_old(test)
    tr_rev = train[train["subject_id"].map(~old_tr)]
    tr_old = train[train["subject_id"].map(old_tr)]
    te_old = test[test["subject_id"].map(old_te)]
    te_rev = test[test["subject_id"].map(~old_te)]
    fits = Parallel(n_jobs=2)(delayed(_fit_n)(t, spec, pen) for t in (tr_rev, tr_old))
    rows = []
    for name, sub, te in [("revisada → antigua", fits[0], te_old), ("antigua → revisada", fits[1], te_rev)]:
        j = _horizon_index(6)
        p_cross = sub.cif(te)["N"][:, j]
        p_all = model.predict_cumulative_incidence(te, [6])["p_N_6m"].to_numpy()
        m, t, s = E._ts(te, "N")
        rows.append({"entrena → prueba": name,
                     "pacientes_entrena": int((tr_rev if name.startswith("rev") else tr_old)["subject_id"].nunique()),
                     "pacientes_prueba": int(te["subject_id"].nunique()),
                     "eventos_N_prueba": int(te.loc[m, "status_N"].eq(1).sum()),
                     "C_N_otra_epoca": E.c_index(te, pd.Series(p_cross, te.index), "N"),
                     "C_N_modelo_todo": E.c_index(te, pd.Series(p_all, te.index), "N"),
                     "IPA_N_otra_epoca": E.scaled_brier(te, pd.Series(p_cross, te.index), "N", 6),
                     "IPA_N_modelo_todo": E.scaled_brier(te, pd.Series(p_all, te.index), "N", 6),
                     "pred_6m_otra_epoca": float(p_cross[m.to_numpy()].mean()),
                     "obs_6m": float(E.aalen_johansen(t, s, 6 * DPM, 1))})
    return rows


# ── 4 · Momento de la enfermedad ─────────────────────────────────────
def by_stage(model, test):
    p = model.predict_cumulative_incidence(test, [6])
    d = test.assign(fu=test["day"] / DPM)
    cuts = {
        "Meses desde la 1.ª visita": pd.cut(d["fu"], [-1, 0.5, 6, 12, 24, np.inf],
                                            labels=["1.ª visita", "0,5-6", "6-12", "12-24", "> 24"]),
        "Estadio de King's (regiones)": d["kings_regions"].map({0: "0", 1: "1", 2: "2", 3: "3"}),
        "FVC (%)": pd.cut(d["fvc_last"], [0, 50, 65, 80, np.inf], labels=["< 50", "50-65", "65-80", "≥ 80"], right=False),
        "Meses desde el inicio": pd.cut(d["months_since_onset"], [0, 12, 24, 36, np.inf],
                                        labels=["< 12", "12-24", "24-36", "≥ 36"], right=False),
    }
    rows = []
    for dim, grp in cuts.items():
        for lev in grp.cat.categories if hasattr(grp, "cat") else sorted(grp.dropna().unique()):
            idx = grp == lev
            sub = d[idx]
            r = {"dimensión": dim, "grupo": str(lev), "pacientes": int(sub["subject_id"].nunique()), "visitas": int(len(sub))}
            for ev in ["N", "R"]:
                m, t, s = E._ts(sub, ev)
                n_ev = int((s == 1).sum())
                r[f"eventos_{ev}"] = n_ev
                r[f"C_{ev}"] = E.c_index(sub, p.loc[sub.index, f"p_{ev}_6m"], ev) if n_ev >= 20 and r["pacientes"] >= MIN_PAT else np.nan
            rows.append(r)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default=None)
    ap.add_argument("--data", default="raw")
    a = ap.parse_args()
    t0 = time.time()
    model, metrics, meta = registry.load_version(a.version) if a.version else registry.load_active()
    path = build_dataset(a.data, "item12", True)
    lm = _landmarks(path)
    train, test = F.patient_split(lm)
    spec = {**F.DEFAULT_SPEC, **spec_of("L")}
    pen = meta.get("penalizer", 0.005)
    out = {"version": a.version or registry.active_version()}
    print("1 · ¿Qué llegará antes?…", flush=True); out["r_first"] = r_first(model, test)
    print("2 · Explicaciones…", flush=True); out["explicaciones"] = explanations(model, test)
    print("4 · Momento de la enfermedad…", flush=True); out["momento"] = by_stage(model, test)
    print("3 · Épocas (dos modelos)…", flush=True); out["epocas"] = epochs(model, train, test, spec, pen)
    out["segundos"] = round(time.time() - t0)
    tag = "proact" if a.data == "raw" else a.data
    (ROOT / "reports" / f"validacion_modelo_{tag}.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=float))
    write_md(out, ROOT / "reports" / f"validacion_modelo_{tag}.md")
    print(json.dumps(out, indent=1, ensure_ascii=False, default=float))


def write_md(o, path):
    rf, ex = o["r_first"], o["explicaciones"]
    L = [f"# Validación de lo que enseña la ficha · modelo {o['version']}", "",
         "Pacientes de prueba (no vistos al entrenar). Solo cifras agregadas.", "",
         "## 1 · «Si aparece uno de los dos, ¿cuál antes?» (#21)", "",
         f"Visitas con sonda o VNI en los 12 meses siguientes: **{rf['visitas']}** ({rf['pacientes']} pacientes); "
         f"la VNI llegó primero en el {rf['R_primero_%']} % (empates en la misma visita, excluidos: {rf['empates_misma_visita_%']} %).", "",
         f"- AUC: **{rf['AUC'][0]:.3f}** (IC 95 % {rf['AUC'][1]:.3f}-{rf['AUC'][2]:.3f}) · acierto con corte 50 %: {rf['acierto_%']} % · pendiente de calibración: {rf['pendiente_calibracion']:.2f}", "",
         "Lo que dice la ficha frente a lo que pasó:", "", pd.DataFrame(rf["por_texto"]).to_markdown(index=False), "",
         "Por quintiles de lo predicho:", "", pd.DataFrame(rf["por_quintil"]).to_markdown(index=False), "",
         "## 2 · Explicaciones: fidelidad y estabilidad (#22-#23)", ""]
    rows = []
    for ev, r in ex.items():
        rows.append({"evento": ev, "pacientes": r["pacientes"], "R² 3 factores vs riesgo total": r["R2_top3_vs_total"],
                     "peso de los 3 factores (mediana %)": r["peso_top3_mediana_%"],
                     "mismo sentido que el total %": r["mismo_sentido_top3_%"],
                     "factor principal igual en bootstrap (mediana %)": r.get("mismo_factor_principal_mediana_%"),
                     "pacientes con factor estable (≥ 80 % de modelos) %": r.get("pacientes_factor_estable_80_%"),
                     "solape del top-3 %": r.get("solape_top3_medio_%"),
                     "pacientes con dominio estable (≥ 80 %) %": r.get("pacientes_dominio_estable_80_%")})
    L += [pd.DataFrame(rows).to_markdown(index=False), ""]
    for ev, r in ex.items():
        L += [f"Factor principal ({ev}): " + ", ".join(f"{k} {v} %" for k, v in r["factor_principal_%"].items()), ""]
    L += ["## 3 · Robustez entre épocas (M8): entrenar con una escala y probar en la otra", "",
          "Solo sonda: la VNI no se puede definir con la escala antigua.", "",
          pd.DataFrame(o["epocas"]).round(3).to_markdown(index=False), "",
          "## 4 · Rendimiento según el momento de la enfermedad (C-index a 6 meses)", "",
          f"Grupos con < {MIN_PAT} pacientes o < 20 eventos: sin C-index.", "",
          pd.DataFrame(o["momento"]).round(3).to_markdown(index=False), ""]
    path.write_text("\n".join(L))


if __name__ == "__main__":
    main()
