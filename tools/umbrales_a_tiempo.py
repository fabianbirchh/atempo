"""¿Dónde poner el rojo y el amarillo para que el aviso llegue A TIEMPO? (docs/15 · M36)

Hasta ahora los umbrales se medían con «¿necesitará sonda en 6 meses?» y por VISITA. Pero el
objetivo de Atempo es que el aviso llegue **mientras la gastrostomía aún es segura (FVC ≥ 50 %)**, y
la decisión se toma por PACIENTE. Aquí se recorre cada umbral posible y, por paciente, se mide:

  · detecta      : de los pacientes que llegarán a la sonda (evento N), a cuántos avisa ≥ 1 mes antes
  · a tiempo     : … y con la FVC aún ≥ 50 % en el momento del aviso (lo que piden las guías)
  · antelación   : meses entre el primer aviso y la sonda (mediana)
  · coste        : % de pacientes que reciben algún aviso, y de esos avisos cuántos acaban en sonda en
                   12 meses (avisos por cada sonda = 1 / VPP)

Las reglas son las MISMAS que el nivel de alerta de la app (`semaforo.lights`): rojo = riesgo de sonda a 6 m ≥
umbral rojo o ventana segura ≤ 3 meses; amarillo = riesgo ≥ umbral amarillo o ventana ≤ 6 meses.

Cómo se elige (siempre con predicciones FUERA DE PLIEGUE del entrenamiento, recalibradas como el
modelo; la prueba solo se usa para medir una vez):

  1. Rojo «óptimo» para cada relación de daños N:1 (N = cuánto peor es llegar tarde que avisar de más):
     el umbral que maximiza el beneficio neto POR PACIENTE
        BN = (avisos a tiempo − avisos a quien no llega a necesitar sonda × 1/N) / pacientes
     y se compara con el de la fórmula 1/(1+N), que hoy usa la app.
  2. Amarillo: el umbral más alto (y nunca por encima del rojo 4:1) con el que rojo + amarillo avisa
     a tiempo al ≥ 90 % de los que se pueden avisar a tiempo (el techo es lo que se consigue
     avisando con cualquier riesgo).
  3. Estabilidad: bootstrap de pacientes (los umbrales elegidos, con su intervalo del 95 %).
  4. Por tipo de inicio (bulbar / espinal): ¿haría falta un umbral distinto?

    python tools/umbrales_a_tiempo.py --data raw --jobs 5           # ~5-10 min
    python tools/umbrales_a_tiempo.py --data synthetic --jobs 2     # prueba

Escribe reports/umbrales_a_tiempo_<proact|synthetic>.md/.json y una figura. Solo cifras agregadas.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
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
from joblib import Parallel, delayed  # noqa: E402

from pegasus import config, features as F, models, predict, registry, retrain, semaforo  # noqa: E402

DPM = config.DAYS_PER_MONTH
GRID = np.round(np.arange(0.03, 0.405, 0.005), 3)
HARMS = (2, 3, 4, 6, 9)
MIN_LEAD_MONTHS = 1.0
FVC_SAFE = 50.0
HORIZON_PPV_DAYS = 12 * DPM
TARGET_YELLOW = 0.90
BOOT = 300
SHOW = (0.05, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30)


# ── Predicciones (mismas reglas que la ficha) ─────────────────────────
def _oof_fold(train, tr, va, pen, spec, recal):
    m = models.CauseSpecificCox(penalizer=pen, spec=spec).fit(train.iloc[tr])
    m.recal_ = recal
    return semaforo.components(m, train.iloc[va])


def oof_components(model, train, pen, spec, jobs):
    recal = getattr(model, "recal_", {}) or {}
    parts = Parallel(n_jobs=min(jobs, 5))(delayed(_oof_fold)(train, tr, va, pen, spec, recal)
                                          for tr, va in models.cv_folds(train, 5))
    return pd.concat(parts).reindex(train.index)


# ── Tabla por paciente × umbral ───────────────────────────────────────
def patient_matrix(df: pd.DataFrame, comp: pd.DataFrame, wcut: float) -> dict:
    """Para cada paciente y cada umbral de GRID: si recibe aviso, cuándo y con qué FVC.
    Aviso en una visita = riesgo ≥ umbral o ventana segura ≤ `wcut` meses (visitas aún sin sonda)."""
    at = df["at_risk_N"].astype(bool).to_numpy()
    d = df.loc[at, ["subject_id", "day", "fvc_last", "N_day", "N_at_baseline", "death_day", "last_day",
                    "bulbar_onset"]].copy()
    c = comp.loc[d.index]
    w = c["window"].where(~c["has_r"]).fillna(99).to_numpy()
    d["umax"] = np.where(w <= wcut, np.inf, c["p_n6"].to_numpy())   # mayor umbral con el que avisa
    d = d.sort_values(["subject_id", "day"])
    pats = d.groupby("subject_id", sort=True)
    ids = np.array(list(pats.groups.keys()))
    n, k = len(ids), len(GRID)
    alert_day = np.full((n, k), np.nan)
    fvc_alert = np.full((n, k), np.nan)
    for i, (_, g) in enumerate(pats):
        # FVC en el aviso: la última conocida; si no hay, la SIGUIENTE medida (la FVC en ELA no sube: si
        # después era ≥ 50 %, en el aviso también). Sin esto, avisar antes podía contar como «no a tiempo»
        # solo porque esa visita no tenía espirometría. Sin ninguna FVC posterior: desconocida (no cuenta).
        fvc_s = g["fvc_last"].astype(float)
        um, day, fvc = g["umax"].to_numpy(), g["day"].to_numpy(float), fvc_s.fillna(fvc_s.bfill()).to_numpy(float)
        # primera visita con umax ≥ u, para cada u (umax acumulado → búsqueda)
        cm = np.maximum.accumulate(um)
        j = np.searchsorted(cm, GRID, side="left")
        ok = j < len(cm)
        alert_day[i, ok] = day[j[ok]]
        fvc_alert[i, ok] = fvc[j[ok]]
    first = pats["day"].min().to_numpy(float)
    info = pats.agg(N_day=("N_day", "first"), base=("N_at_baseline", "first"), death_day=("death_day", "first"),
                    last_day=("last_day", "first"), bulbar=("bulbar_onset", "first"))
    nday = info["N_day"].to_numpy(float)
    event = ~np.isnan(nday) & ~info["base"].astype(bool).to_numpy() & (nday > first)
    alerted = ~np.isnan(alert_day)
    lead = (nday[:, None] - alert_day) / DPM
    useful = alerted & event[:, None] & (lead >= MIN_LEAD_MONTHS)
    timely = useful & (fvc_alert >= FVC_SAFE)
    # coste: el primer aviso, ¿acaba en sonda en 12 meses? (evaluable si se sabe)
    dd, ld = info["death_day"].to_numpy(float), info["last_day"].to_numpy(float)
    ev12 = alerted & ~np.isnan(nday)[:, None] & (nday[:, None] - alert_day <= HORIZON_PPV_DAYS)
    died = alerted & ~ev12 & ~np.isnan(dd)[:, None] & (dd[:, None] - alert_day <= HORIZON_PPV_DAYS)
    known = ev12 | died | (alerted & (ld[:, None] - alert_day >= HORIZON_PPV_DAYS))
    # Falsa alarma (para el beneficio neto) = aviso a quien NO llega a necesitar la sonda en todo el
    # seguimiento conocido. Quien la necesita más de 12 meses después NO cuenta como falsa alarma: si no,
    # se contaría como acierto y fallo a la vez y se castigaría avisar pronto (el umbral óptimo no bajaría
    # al subir la relación de daños).
    never = np.isnan(nday)[:, None]
    fp = alerted & never & (died | (ld[:, None] - alert_day >= HORIZON_PPV_DAYS))
    return {"ids": ids, "event": event, "alerted": alerted, "useful": useful, "timely": timely,
            "lead": np.where(useful, lead, np.nan), "fvc_alert": fvc_alert, "ev12": ev12, "died": died,
            "fp": fp, "known": known, "bulbar": info["bulbar"].to_numpy(float)}


def curve(M: dict, w: np.ndarray | None = None) -> pd.DataFrame:
    """Métricas por umbral; `w` = peso de cada paciente (para el bootstrap)."""
    w = np.ones(len(M["ids"])) if w is None else w
    ev = M["event"] * w
    n_ev, n = ev.sum(), w.sum()
    wk = M["known"] * w[:, None]
    out = pd.DataFrame({"umbral": GRID})
    out["detecta_%"] = 100 * (M["useful"] * w[:, None]).sum(0) / n_ev
    out["a_tiempo_%"] = 100 * (M["timely"] * w[:, None]).sum(0) / n_ev
    out["pacientes_con_aviso_%"] = 100 * (M["alerted"] * w[:, None]).sum(0) / n
    known = wk.sum(0)
    out["aciertan_los_avisos_%"] = np.where(known > 0, 100 * (M["ev12"] * w[:, None]).sum(0) / np.maximum(known, 1e-9), np.nan)
    out["fallecen_sin_sonda_%"] = np.where(known > 0, 100 * (M["died"] * w[:, None]).sum(0) / np.maximum(known, 1e-9), np.nan)
    out["avisos_por_sonda"] = 100 / out["aciertan_los_avisos_%"]
    if w is None or np.all(w == 1):
        out["antelacion_mediana_meses"] = np.nanmedian(M["lead"], axis=0)
    tp = (M["timely"] * w[:, None]).sum(0) / n
    fp = (M["fp"] * w[:, None]).sum(0) / n
    for h in HARMS:
        out[f"BN_{h}"] = tp - fp / h
    return out


def choose(cr: pd.DataFrame, cy: pd.DataFrame) -> dict:
    """Rojo óptimo por relación de daños (máximo BN) y amarillo (≥ 90 % del techo «a tiempo»)."""
    out = {f"rojo_{h}": float(cr.loc[cr[f"BN_{h}"].idxmax(), "umbral"]) for h in HARMS}
    ceiling = cy["a_tiempo_%"].max()
    ok = cy[(cy["a_tiempo_%"] >= TARGET_YELLOW * ceiling) & (cy["umbral"] <= out["rojo_4"])]   # amarillo ≤ rojo
    out["amarillo"] = float(ok["umbral"].max()) if len(ok) else float(GRID[0])
    out["techo_a_tiempo_%"] = float(ceiling)
    return out


def bootstrap(Mr: dict, My: dict, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = len(Mr["ids"])
    rows = []
    for _ in range(BOOT):
        w = np.bincount(rng.integers(0, n, n), minlength=n).astype(float)
        rows.append(choose(curve(Mr, w), curve(My, w)))
    return pd.DataFrame(rows)


def subset(M: dict, mask: np.ndarray) -> dict:
    return {k: (v[mask] if isinstance(v, np.ndarray) and len(v) == len(mask) else v) for k, v in M.items()}


def at(c: pd.DataFrame, u: float) -> pd.Series:
    return c.iloc[int(np.argmin(np.abs(c["umbral"].to_numpy() - u)))]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="raw", choices=["raw", "synthetic"])
    ap.add_argument("--version", default=None)
    ap.add_argument("--jobs", type=int, default=5)
    a = ap.parse_args()
    t0 = time.time()
    tag = "proact" if a.data == "raw" else a.data
    model, metrics, meta = registry.load_version(a.version) if a.version else registry.load_active()
    label = meta.get("version", a.version or registry.active_version())
    pen = meta.get("penalizer") or 0.005
    spec = {**F.DEFAULT_SPEC, **(meta.get("spec") or {})}
    cur_red = float(predict.semaphore_threshold(metrics))          # lo que usa hoy la app
    cur_yel = float(predict.yellow_threshold(metrics, cur_red))

    lm = retrain.landmarks_for_source(a.data)
    train, test = F.patient_split(lm)
    print("▶ predicciones fuera de pliegue…", flush=True)
    comp_tr = oof_components(model, train, pen, spec, a.jobs)
    comp_te = semaforo.components(model, test)

    Mr_tr, My_tr = patient_matrix(train, comp_tr, config.RED_WINDOW_MONTHS), patient_matrix(train, comp_tr, config.YELLOW_WINDOW_MONTHS)
    Mr_te, My_te = patient_matrix(test, comp_te, config.RED_WINDOW_MONTHS), patient_matrix(test, comp_te, config.YELLOW_WINDOW_MONTHS)
    cr_tr, cy_tr = curve(Mr_tr), curve(My_tr)
    cr_te, cy_te = curve(Mr_te), curve(My_te)
    ch = choose(cr_tr, cy_tr)
    print("▶ bootstrap…", flush=True)
    bt = bootstrap(Mr_tr, My_tr)
    ci = {k: (float(bt[k].quantile(0.025)), float(bt[k].quantile(0.975))) for k in bt.columns}

    # Por tipo de inicio (elegido en entrenamiento, medido en prueba)
    sub = {}
    for name, val in [("Inicio bulbar", 1.0), ("Inicio espinal", 0.0)]:
        mtr, mte = Mr_tr["bulbar"] == val, Mr_te["bulbar"] == val
        c_r, c_y = curve(subset(Mr_tr, mtr)), curve(subset(My_tr, mtr))
        sub[name] = {"eleccion": choose(c_r, c_y), "prueba_rojo": curve(subset(Mr_te, mte)),
                     "prueba_amarillo": curve(subset(My_te, mte)), "pacientes_prueba": int(mte.sum()),
                     "con_sonda_prueba": int(Mr_te["event"][mte].sum())}

    # ── Informe ───────────────────────────────────────────────────────
    cols = ["umbral", "detecta_%", "a_tiempo_%", "antelacion_mediana_meses", "pacientes_con_aviso_%",
            "aciertan_los_avisos_%", "avisos_por_sonda", "fallecen_sin_sonda_%"]

    def tab(c):
        return pd.DataFrame([at(c, u)[cols] for u in SHOW]).round(2).to_markdown(index=False)

    rows = [{"regla": f"Actual (app): rojo {cur_red:.0%}", "relacion": "4:1 fórmula", "umbral": cur_red}]
    for h in HARMS:
        rows.append({"regla": f"Daños {h}:1 · fórmula 1/(1+N)", "relacion": f"{h}:1", "umbral": 1 / (1 + h)})
        rows.append({"regla": f"Daños {h}:1 · óptimo con datos (BN por paciente)", "relacion": f"{h}:1",
                     "umbral": ch[f"rojo_{h}"], "IC95": f"{ci[f'rojo_{h}'][0]:.0%}-{ci[f'rojo_{h}'][1]:.0%}"})
    summ = []
    for r in rows:
        m = at(cr_te, r["umbral"])
        summ.append({**r, "umbral": f"{r['umbral']:.1%}", "IC95": r.get("IC95", "—"),
                     "detecta_%": m["detecta_%"], "a_tiempo_%": m["a_tiempo_%"],
                     "pacientes_con_aviso_%": m["pacientes_con_aviso_%"], "avisos_por_sonda": m["avisos_por_sonda"]})
    summ = pd.DataFrame(summ).round(1)

    ny, nyc = at(cy_te, ch["amarillo"]), at(cy_te, cur_yel)
    sub_rows = []
    for name, s in sub.items():
        e = s["eleccion"]
        sub_rows.append({"grupo": name, "pacientes_prueba": s["pacientes_prueba"], "con_sonda_prueba": s["con_sonda_prueba"],
                         "rojo_optimo_4:1": f"{e['rojo_4']:.1%}", "amarillo": f"{e['amarillo']:.1%}",
                         "a_tiempo_con_rojo_actual_%": round(at(s['prueba_rojo'], cur_red)["a_tiempo_%"], 1),
                         "a_tiempo_con_su_rojo_%": round(at(s['prueba_rojo'], e['rojo_4'])["a_tiempo_%"], 1),
                         "avisos_por_sonda_actual": round(at(s['prueba_rojo'], cur_red)["avisos_por_sonda"], 2),
                         "avisos_por_sonda_su_rojo": round(at(s['prueba_rojo'], e['rojo_4'])["avisos_por_sonda"], 2)})

    fig, ax = plt.subplots(1, 2, figsize=(10.5, 4))
    for c, lab, col in [(cr_te, "Rojo (ventana ≤ 3 m)", "#A6322D"), (cy_te, "Rojo + amarillo (ventana ≤ 6 m)", "#d97706")]:
        ax[0].plot(c["umbral"] * 100, c["a_tiempo_%"], color=col, label=lab)
        ax[0].plot(c["umbral"] * 100, c["detecta_%"], color=col, ls=":", lw=1)
        ax[1].plot(c["avisos_por_sonda"], c["a_tiempo_%"], color=col, label=lab)
    for u, txt in [(cur_red, "rojo actual"), (ch["rojo_4"], "rojo óptimo 4:1")]:
        m = at(cr_te, u)
        ax[1].scatter([m["avisos_por_sonda"]], [m["a_tiempo_%"]], color="#A6322D", zorder=3, s=25)
        ax[1].annotate(f"{txt} ({u:.0%})", (m["avisos_por_sonda"], m["a_tiempo_%"]), fontsize=8,
                       xytext=(6, -10), textcoords="offset points")
    ax[0].set(xlabel="Umbral de riesgo de sonda a 6 meses (%)", ylabel="% de pacientes con sonda",
              title="Línea: avisados a tiempo (FVC ≥ 50 %) · puntos: avisados ≥ 1 mes antes")
    ax[1].set(xlabel="Avisos por cada sonda (1 / acierto)", ylabel="% avisados a tiempo",
              title="Lo que se gana frente a lo que cuesta")
    ax[0].legend(fontsize=8)
    ax[0].title.set_fontsize(9)
    ax[1].title.set_fontsize(9)
    fig.tight_layout()
    fig_path = ROOT / "reports" / "figures" / f"umbrales_a_tiempo_{tag}.png"
    fig_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(fig_path, dpi=150)
    plt.close(fig)

    n_tr, n_te = int(Mr_tr["event"].sum()), int(Mr_te["event"].sum())
    L = [f"# ¿Dónde poner el rojo y el amarillo para avisar A TIEMPO? · modelo {label} · {tag}", "",
         f"![Umbrales a tiempo](figures/{fig_path.name})", "",
         "Por **paciente** (no por visita). **A tiempo** = primer aviso ≥ 1 mes antes de la sonda y con la FVC ≥ 50 % "
         "(guías; si esa visita no tiene FVC, la siguiente medida). Mismas reglas que el nivel de alerta de la app (rojo: riesgo ≥ umbral o ventana ≤ 3 m; amarillo: riesgo ≥ "
         "umbral o ventana ≤ 6 m). Umbrales **elegidos con predicciones fuera de pliegue del entrenamiento** "
         f"({len(Mr_tr['ids'])} pacientes, {n_tr} con sonda); cifras de la tabla, en **prueba** "
         f"({len(Mr_te['ids'])} pacientes, {n_te} con sonda). IC 95 %: bootstrap de pacientes ({BOOT}).", "",
         "**Beneficio neto por paciente** con relación de daños N:1: `(avisados a tiempo − falsas alarmas / N) / "
         "pacientes`. Falsa alarma = aviso a quien no llega a necesitar la sonda (fallece sin ella o sigue ≥ 12 m sin "
         "ella); quien la necesita más tarde no cuenta como falsa alarma. El óptimo con datos es el umbral que lo maximiza.", "",
         "## 🔴 Rojo: fórmula frente a óptimo con datos", "", summ.to_markdown(index=False), "",
         "## 🟡 Amarillo", "",
         f"Techo: avisando con cualquier riesgo, rojo + amarillo llega a tiempo al **{ch['techo_a_tiempo_%']:.0f} %** "
         f"(entrenamiento; el resto ya llega con FVC < 50 % o sin margen). Umbral amarillo más alto que consigue "
         f"≥ {TARGET_YELLOW:.0%} de ese techo: **{ch['amarillo']:.1%}** (IC 95 % {ci['amarillo'][0]:.1%}-{ci['amarillo'][1]:.1%}).", "",
         f"| | umbral | a tiempo (prueba) | detecta | pacientes con aviso | avisos por sonda |",
         f"|---|---|---|---|---|---|",
         f"| Actual | {cur_yel:.1%} | {nyc['a_tiempo_%']:.1f} % | {nyc['detecta_%']:.1f} % | {nyc['pacientes_con_aviso_%']:.1f} % | {nyc['avisos_por_sonda']:.2f} |",
         f"| Elegido con datos | {ch['amarillo']:.1%} | {ny['a_tiempo_%']:.1f} % | {ny['detecta_%']:.1f} % | {ny['pacientes_con_aviso_%']:.1f} % | {ny['avisos_por_sonda']:.2f} |",
         "", "## ¿Un umbral distinto según el tipo de inicio?", "",
         "Elegido en entrenamiento dentro de cada grupo (relación 4:1), medido en prueba.", "",
         pd.DataFrame(sub_rows).to_markdown(index=False), "",
         "## La curva completa (prueba)", "", "### Rojo", "", tab(cr_te), "", "### Rojo + amarillo", "", tab(cy_te), "",
         "## Cómo leerlo", "",
         "- La relación de daños es un **supuesto clínico** (cuánto peor es llegar tarde que plantearla antes); los datos "
         "dicen qué umbral la cumple mejor, no cuál debe ser. Mejor si la fija el equipo clínico (IDIBELL).",
         "- «Falsa alarma» incluye a quien fallece sin sonda (riesgo competitivo): avisar no le hace daño en sí, pero "
         "cuesta conversaciones y pruebas. Quien la necesita más tarde no cuenta como falsa alarma.",
         "- El óptimo por paciente sale más bajo que la fórmula 1/(1+N) porque cada paciente tiene muchas visitas: "
         "con un umbral alto el aviso acaba llegando, pero tarde (FVC < 50 %). La fórmula decide visita a visita; "
         "aquí lo que cuenta es el primer aviso.",
         "- Es una simulación retrospectiva con datos de ensayos: dice que la información estaba, no que el equipo "
         "habría actuado.", "", f"Tiempo: {time.time() - t0:.0f} s"]
    md = ROOT / "reports" / f"umbrales_a_tiempo_{tag}.md"
    md.write_text("\n".join(L) + "\n")
    md.with_suffix(".json").write_text(json.dumps(
        {"modelo": label, "actual": {"rojo": cur_red, "amarillo": cur_yel}, "eleccion": ch, "ic95": ci,
         "resumen_rojo": summ.to_dict(orient="records"), "por_inicio": sub_rows,
         "curva_rojo_prueba": cr_te.round(4).to_dict(orient="records"),
         "curva_amarillo_prueba": cy_te.round(4).to_dict(orient="records")},
        ensure_ascii=False, indent=1, default=float))
    print("\n".join(L))
    print(f"▶ {md.relative_to(ROOT)} · {fig_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
