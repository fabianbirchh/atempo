"""
Generador de datos SINTÉTICOS con el formato de las tablas de PRO-ACT.

Herramienta de desarrollo (no forma parte de la solución): sirve para poder
programar y probar todo el flujo sin tocar datos reales de pacientes.

⚠ Los datos NO son reales ni clínicamente fiables. No sacar conclusiones
  médicas de ellos. Los nombres de columnas imitan PRO-ACT pero hay que
  verificarlos con el diccionario de datos real.

Uso:
    python tools/generate_synthetic.py --n 3000 --seed 42 --out data/synthetic
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DAYS_PER_MONTH = 30.44

# Ensayos simulados: duración (meses) y si usan la escala ANTIGUA (ALSFRS, sin ítems 10-12 separados)
TRIALS = [
    {"trial": "SYN-01", "months": 12, "old_scale": True},
    {"trial": "SYN-02", "months": 12, "old_scale": False},
    {"trial": "SYN-03", "months": 18, "old_scale": False},
    {"trial": "SYN-04", "months": 9, "old_scale": True},
    {"trial": "SYN-05", "months": 12, "old_scale": False},
    {"trial": "SYN-06", "months": 6, "old_scale": False},
    {"trial": "SYN-07", "months": 18, "old_scale": False},
    {"trial": "SYN-08", "months": 12, "old_scale": False},
]

ITEMS = {  # ítem -> dominio
    "Q1_Speech": "bulbar",
    "Q2_Salivation": "bulbar",
    "Q3_Swallowing": "bulbar",
    "Q4_Handwriting": "fine",
    "Q5_Cutting": "fine",
    "Q6_Dressing_and_Hygiene": "fine",
    "Q7_Turning_in_Bed": "gross",
    "Q8_Walking": "gross",
    "Q9_Climbing_Stairs": "gross",
    "R_1_Dyspnea": "resp",
    "R_2_Orthopnea": "resp",
    "R_3_Respiratory_Insufficiency": "resp",
}
# Pequeño desfase (meses) dentro del dominio: unos ítems caen antes que otros
ITEM_OFFSET = {
    "Q1_Speech": 0.0, "Q2_Salivation": 2.0, "Q3_Swallowing": 1.0,
    "Q4_Handwriting": 0.0, "Q5_Cutting": 1.0, "Q6_Dressing_and_Hygiene": 2.0,
    "Q7_Turning_in_Bed": 2.0, "Q8_Walking": 0.0, "Q9_Climbing_Stairs": 0.0,
    "R_1_Dyspnea": 0.0, "R_2_Orthopnea": 2.0, "R_3_Respiratory_Insufficiency": 0.0,
}


def first_crossing(t_grid, values, threshold):
    """Primer tiempo en que values <= threshold (interpolado), o NaN."""
    idx = np.where(values <= threshold)[0]
    if len(idx) == 0:
        return np.nan
    return float(t_grid[idx[0]])


def simulate_patient(sid, rng):
    tr = TRIALS[rng.integers(len(TRIALS))]
    sex = "Male" if rng.random() < 0.6 else "Female"
    age = float(np.clip(rng.normal(57, 11), 25, 85))
    bulbar = rng.random() < 0.28

    # Tiempo desde el inicio de síntomas hasta el inicio del ensayo (meses)
    onset_m = float(np.clip(rng.lognormal(np.log(16), 0.5), 3, 72))
    diag_m = float(np.clip(onset_m - rng.lognormal(np.log(10), 0.5), 0.5, onset_m - 0.5))

    # Velocidad global de progresión (puntos ALSFRS-R / mes)
    rate = rng.lognormal(np.log(1.0), 0.55)
    rate *= 1 + 0.01 * (age - 57) + (0.25 if bulbar else 0)
    rate = float(np.clip(rate, 0.1, 4.0))

    # Multiplicador por dominio: heterogeneidad (quién tiene antes N o R)
    m = {
        "bulbar": rng.lognormal(np.log(1.7 if bulbar else 0.7), 0.35),
        "fine": rng.lognormal(np.log(0.8 if bulbar else 1.3), 0.35),
        "gross": rng.lognormal(np.log(0.8 if bulbar else 1.3), 0.35),
        "resp": rng.lognormal(np.log(0.9), 0.5),
    }
    mean_m = np.mean(list(m.values()))
    # puntos/mes por ítem: la suma de los 12 ítems ≈ rate cuando todos los dominios ya caen
    per_item = {d: rate * (v / mean_m) / 12.0 for d, v in m.items()}
    # Retraso (meses desde el inicio) hasta que empieza a caer cada dominio
    lag = {d: rng.uniform(6, 22) for d in m}
    lag["bulbar" if bulbar else rng.choice(["fine", "gross"])] = 0.0
    lag["resp"] = rng.uniform(8, 26)

    # Malla temporal fina (meses desde el inicio de síntomas) para la "verdad"
    t_grid = np.arange(0, onset_m + 60, 0.25)

    def latent(item, t):
        d = ITEMS[item]
        return np.clip(4 - per_item[d] * np.maximum(0, t - lag[d] - ITEM_OFFSET[item]), 0, 4)

    swallow = latent("Q3_Swallowing", t_grid)
    resp_insuf = latent("R_3_Respiratory_Insufficiency", t_grid)
    fvc_offset = rng.normal(-5, 9)

    def fvc_pct(t):
        lat = latent("R_1_Dyspnea", t) * 0.5 + latent("R_3_Respiratory_Insufficiency", t) * 0.5
        return np.clip(100 * (lat / 4) ** 1.5 + fvc_offset, 5, 130)

    # ── Eventos verdaderos (meses desde el inicio) ──
    t_N = first_crossing(t_grid, swallow, 1.5)  # necesita sonda
    t_peg = np.nan
    if not np.isnan(t_N) and rng.random() < 0.78:  # algunos rechazan la PEG
        t_peg = t_N + rng.uniform(0, 2.0)
    t_fvc50 = first_crossing(t_grid, fvc_pct(t_grid), 50)
    t_niv = np.nan
    if not np.isnan(t_fvc50) and rng.random() < 0.85:
        t_niv = t_fvc50 + rng.uniform(-1.0, 2.0)
    t_death = first_crossing(t_grid, resp_insuf, 0.6)
    if not np.isnan(t_death):
        t_death += rng.uniform(0, 4)
    if rng.random() < 0.03:  # muerte por otras causas
        t_other = onset_m + rng.uniform(0, 24)
        t_death = t_other if np.isnan(t_death) else min(t_death, t_other)

    # ── Calendario de visitas (días relativos al inicio del ensayo = PRO-ACT "Delta") ──
    trial_end = tr["months"] * DAYS_PER_MONTH
    dropout = rng.exponential(30 * DAYS_PER_MONTH)
    death_day = (t_death - onset_m) * DAYS_PER_MONTH if not np.isnan(t_death) else np.inf
    end_day = min(trial_end, dropout, death_day - 1)

    days, d = [0.0], 0.0
    while True:
        step = 30 if d < 90 else rng.choice([60, 90])
        d += step + rng.integers(-7, 8)
        if d > end_day:
            break
        days.append(float(d))
    days = np.array(days)
    t_visits = onset_m + days / DAYS_PER_MONTH  # meses desde el inicio

    # ── Tabla ALSFRS ──
    alsfrs_rows = []
    prev = {}
    for day, t in zip(days, t_visits):
        row = {"subject_id": sid, "ALSFRS_Delta": int(round(day))}
        for item in ITEMS:
            v = float(latent(item, t)) + rng.normal(0, 0.35)
            v = int(np.clip(round(v), 0, 4))
            if item in prev:  # sin grandes mejoras espurias
                v = min(v, prev[item] + 1)
            prev[item] = v
            row[item] = v
        # Ítem 12: si ya lleva VNI, ≤ 3 (y cae con el tiempo)
        on_niv = not np.isnan(t_niv) and t >= t_niv
        if on_niv:
            months_on = t - t_niv
            row["R_3_Respiratory_Insufficiency"] = int(max(0, 3 - months_on // 6))
        elif row["R_3_Respiratory_Insufficiency"] < 4:
            row["R_3_Respiratory_Insufficiency"] = 4  # sin VNI → 4
        # Ítem 3: con sonda ≤ 1
        on_peg = not np.isnan(t_peg) and t >= t_peg
        if on_peg:
            row["Q3_Swallowing"] = min(row["Q3_Swallowing"], 1)
        # Ítem 5: versión a (sin gastrostomía) o b (con gastrostomía)
        q5 = row.pop("Q5_Cutting")
        row["Q5a_Cutting_without_Gastrostomy"] = np.nan if on_peg else q5
        row["Q5b_Cutting_with_Gastrostomy"] = q5 if on_peg else np.nan

        if tr["old_scale"]:
            # Escala antigua: un único ítem respiratorio
            row["Q10_Respiratory"] = int(min(row["R_1_Dyspnea"], row["R_3_Respiratory_Insufficiency"]))
            for r in ("R_1_Dyspnea", "R_2_Orthopnea", "R_3_Respiratory_Insufficiency"):
                row[r] = np.nan
        else:
            row["Q10_Respiratory"] = np.nan
        alsfrs_rows.append(row)

    # ── FVC (3 intentos, % del teórico y litros) ──
    pred_l = (4.6 if sex == "Male" else 3.4) * (1 - 0.004 * (age - 50))
    fvc_rows = []
    for day, t in zip(days, t_visits):
        if rng.random() < 0.15:
            continue
        base = float(fvc_pct(t))
        row = {"subject_id": sid, "Forced_Vital_Capacity_Delta": int(round(day))}
        for k in (1, 2, 3):
            p = float(np.clip(base + rng.normal(0, 5) - (k - 1) * abs(rng.normal(0, 2)), 5, 140))
            row[f"pct_of_Normal_Trial_{k}"] = round(p, 1)
            row[f"Subject_Liters_Trial_{k}"] = round(p / 100 * pred_l, 2)
        fvc_rows.append(row)

    # ── Constantes vitales (peso) ──
    w0 = float(np.clip(rng.normal(80 if sex == "Male" else 65, 12), 40, 140))
    height = float(np.clip(rng.normal(176 if sex == "Male" else 163, 7), 145, 200))
    vit_rows = []
    for day, t in zip(days, t_visits):
        if rng.random() < 0.10:
            continue
        months_in = day / DAYS_PER_MONTH
        bulbar_loss = 4 - float(latent("Q3_Swallowing", t))
        if not np.isnan(t_peg) and t >= t_peg:
            peg_month = (t_peg - onset_m)
            loss = 0.15 * max(0, peg_month) + 0.35 * bulbar_loss * max(0, peg_month) / 4
            loss -= 0.1 * (months_in - peg_month)  # se estabiliza/recupera tras la PEG
        else:
            loss = 0.15 * months_in + 0.35 * bulbar_loss * months_in / 4
        w = w0 - loss + rng.normal(0, 0.8)
        vit_rows.append({"subject_id": sid, "Vital_Signs_Delta": int(round(day)),
                         "Weight": round(w, 1), "Height": round(height, 1)})

    # ── Tablas estáticas ──
    demo = {"subject_id": sid, "Demographics_Delta": 0, "Age": int(age), "Sex": sex}
    hist = {"subject_id": sid,
            "Site_of_Onset": "Onset: Bulbar" if bulbar else "Onset: Limb",
            "Onset_Delta": int(round(-onset_m * DAYS_PER_MONTH)),
            "Diagnosis_Delta": int(round(-diag_m * DAYS_PER_MONTH))}
    death_followup = trial_end + 12 * DAYS_PER_MONTH  # seguimiento vital tras el ensayo
    died = np.isfinite(death_day) and death_day <= death_followup
    death = {"subject_id": sid, "Subject_Died": "Yes" if died else "No",
             "Death_Days": int(round(death_day)) if died else np.nan}
    rilu = {"subject_id": sid, "Subject_used_Riluzole": "Yes" if rng.random() < 0.75 else "No",
            "Riluzole_use_Delta": 0}

    def to_day(tm):
        return np.nan if np.isnan(tm) else round((tm - onset_m) * DAYS_PER_MONTH)

    truth = {"subject_id": sid, "trial": tr["trial"], "old_scale": tr["old_scale"],
             "bulbar_onset": bulbar, "rate_pts_month": round(rate, 3),
             "true_N_day": to_day(t_N), "true_PEG_day": to_day(t_peg),
             "true_FVC50_day": to_day(t_fvc50), "true_NIV_day": to_day(t_niv),
             "true_death_day": None if not np.isfinite(death_day) else round(death_day),
             "last_visit_day": int(days[-1]),
             "R_before_N": (not np.isnan(t_niv)) and (np.isnan(t_N) or t_niv < t_N)}
    return alsfrs_rows, fvc_rows, vit_rows, demo, hist, death, rilu, truth


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data/synthetic")
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    tables = {k: [] for k in ("alsfrs", "fvc", "vitals", "demo", "hist", "death", "rilu", "truth")}
    for i in range(args.n):
        sid = 900000 + i
        a, f, v, dm, h, de, r, tr = simulate_patient(sid, rng)
        tables["alsfrs"] += a
        tables["fvc"] += f
        tables["vitals"] += v
        tables["demo"].append(dm)
        tables["hist"].append(h)
        tables["death"].append(de)
        tables["rilu"].append(r)
        tables["truth"].append(tr)

    alsfrs = pd.DataFrame(tables["alsfrs"])
    q = ["Q1_Speech", "Q2_Salivation", "Q3_Swallowing", "Q4_Handwriting",
         "Q5a_Cutting_without_Gastrostomy", "Q5b_Cutting_with_Gastrostomy",
         "Q6_Dressing_and_Hygiene", "Q7_Turning_in_Bed", "Q8_Walking", "Q9_Climbing_Stairs"]
    q5 = alsfrs["Q5a_Cutting_without_Gastrostomy"].fillna(alsfrs["Q5b_Cutting_with_Gastrostomy"])
    base9 = alsfrs[["Q1_Speech", "Q2_Salivation", "Q3_Swallowing", "Q4_Handwriting",
                    "Q6_Dressing_and_Hygiene", "Q7_Turning_in_Bed", "Q8_Walking",
                    "Q9_Climbing_Stairs"]].sum(axis=1) + q5
    resp_r = alsfrs[["R_1_Dyspnea", "R_2_Orthopnea", "R_3_Respiratory_Insufficiency"]]
    alsfrs["ALSFRS_Total"] = np.where(alsfrs["Q10_Respiratory"].notna(),
                                      base9 + alsfrs["Q10_Respiratory"], np.nan)
    alsfrs["ALSFRS_R_Total"] = np.where(resp_r.notna().all(axis=1), base9 + resp_r.sum(axis=1), np.nan)
    cols = ["subject_id"] + q + ["Q10_Respiratory", "R_1_Dyspnea", "R_2_Orthopnea",
                                 "R_3_Respiratory_Insufficiency", "ALSFRS_Total",
                                 "ALSFRS_R_Total", "ALSFRS_Delta"]
    alsfrs[cols].to_csv(out / "PROACT_ALSFRS.csv", index=False)
    pd.DataFrame(tables["fvc"]).to_csv(out / "PROACT_FVC.csv", index=False)
    pd.DataFrame(tables["vitals"]).to_csv(out / "PROACT_VITALSIGNS.csv", index=False)
    pd.DataFrame(tables["demo"]).to_csv(out / "PROACT_DEMOGRAPHICS.csv", index=False)
    pd.DataFrame(tables["hist"]).to_csv(out / "PROACT_ALSHISTORY.csv", index=False)
    pd.DataFrame(tables["death"]).to_csv(out / "PROACT_DEATHDATA.csv", index=False)
    pd.DataFrame(tables["rilu"]).to_csv(out / "PROACT_RILUZOLE.csv", index=False)
    pd.DataFrame(tables["truth"]).to_csv(out / "_GROUND_TRUTH.csv", index=False)
    print(f"OK: {args.n} pacientes sintéticos en {out}/")


if __name__ == "__main__":
    main()
