"""
Añade a la app N pacientes REALES de PRO-ACT con su seguimiento completo, como si fueran pacientes
que este hospital ya siguió: así «Cómo aprende» (recalibrar, reentrenar) tiene datos de verdad.

    python tools/seed_proact.py                       # 50 pacientes
    python tools/seed_proact.py --n 80 --data-root ../../data
    python tools/seed_proact.py --remove              # los quita (y solo a ellos)

Reglas:
- Solo pacientes de la PRUEBA del modelo (la misma partición por paciente que al entrenar): el modelo
  no los vio, así que aprender de ellos o comprobarse con ellos es honesto.
- Solo con la escala revisada (ALSFRS-R, con R1-R3), como la que se rellena en la app.
- Se guardan con origen «proact»: nunca se envían a un LLM externo (narrador con plantillas).
- La base de datos (data/pegasus.db) no se sube a GitHub: ningún dato de PRO-ACT sale del ordenador.
- Fechas inventadas a partir de los días relativos de PRO-ACT: la última visita, hace 1-12 meses.
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from pegasus import db, features, load, predict, registry  # noqa: E402

ITEMS = ["q1", "q2", "q3", "q4", "q5a", "q5b", "q6", "q7", "q8", "q9", "r1", "r2", "r3"]


def test_subjects(data_root: Path) -> set:
    """Pacientes de prueba del modelo PRO-ACT (misma partición que al entrenar)."""
    lm = pd.read_pickle(data_root / "processed" / "landmarks_raw_v2.pkl")
    _, te = features.patient_split(lm)
    return set(te["subject_id"])


def remove(conn) -> int:
    ids = [r[0] for r in conn.execute("SELECT patient_id FROM patients WHERE origen='proact'")]
    for pid in ids:
        db.delete_patient(conn, pid)
    return len(ids)


def seed(conn, d: dict, pool: set, n: int, seed: int = 11) -> int:
    a, f, w, pats = d["alsfrs"], d["fvc"], d["weight"], d["patients"].set_index("subject_id")
    a = a[a["subject_id"].isin(pool)]
    per = a.groupby("subject_id").agg(nv=("day", "size"), rev=("revised", "min"), r1=("r1", "count"))
    ok = per[(per["nv"] >= 4) & (per["rev"] == 1) & (per["r1"] == per["nv"])].index
    ok = [s for s in ok if s in pats.index and pd.notna(pats.loc[s, "age"]) and pd.notna(pats.loc[s, "male"])
          and pd.notna(pats.loc[s, "onset_day"])]
    rng = np.random.default_rng(seed)
    chosen = rng.choice(sorted(ok), size=min(n, len(ok)), replace=False)
    start = 1 + (conn.execute("SELECT COUNT(*) FROM patients WHERE origen='proact'").fetchone()[0])
    today = date.today()
    val = lambda x: None if pd.isna(x) else int(x)  # noqa: E731
    for i, sid in enumerate(chosen, start):
        va = a[a["subject_id"] == sid].sort_values("day").drop_duplicates("day")
        vf = f[f["subject_id"] == sid].groupby("day")["fvc_pct"].mean()
        vw = w[w["subject_id"] == sid].groupby("day")[["weight_kg", "height_cm"]].mean()
        p = pats.loc[sid]
        t0 = today - timedelta(days=int(va["day"].max()) + int(rng.integers(30, 365)))
        height = vw["height_cm"].dropna().median() if len(vw) else None
        diag = p["diagnosis_day"] if pd.notna(p["diagnosis_day"]) else None
        pid = db.add_patient(
            conn, alias=f"PA-{i:03d}", sex="M" if p["male"] == 1 else "F", birth_year=int(t0.year - p["age"]),
            onset_date=t0 + timedelta(days=int(p["onset_day"])),
            diagnosis_date=None if diag is None else t0 + timedelta(days=int(diag)),
            onset_site="bulbar" if p["bulbar_onset"] == 1 else "espinal", riluzole=bool(p["riluzole"] == 1),
            height_cm=float(height) if height and pd.notna(height) else None, demo=True, origen="proact")
        for _, r in va.iterrows():
            day = r["day"]
            conn.execute(
                "INSERT INTO visits (patient_id, visit_date, q1,q2,q3,q4,q5a,q5b,q6,q7,q8,q9,"
                " r1_dyspnea, r2_orthopnea, r3_resp_insufficiency, fvc_pct, weight_kg)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (pid, (t0 + timedelta(days=int(day))).isoformat(), *[val(r[k]) for k in ITEMS],
                 float(vf[day]) if day in vf.index and pd.notna(vf[day]) else None,
                 float(vw.loc[day, "weight_kg"]) if day in vw.index and pd.notna(vw.loc[day, "weight_kg"]) else None))
        if p.get("died") == 1 and pd.notna(p.get("death_day")):
            conn.execute("INSERT INTO outcomes (patient_id, event_type, event_date, source) VALUES (?,?,?,?)",
                         (pid, "death", (t0 + timedelta(days=int(p["death_day"]))).isoformat(), "proact"))
    conn.commit()
    return len(chosen)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--data-root", type=Path, default=ROOT / "data",
                    help="carpeta con raw/ (PRO-ACT) y processed/landmarks_raw_v2.pkl")
    ap.add_argument("--remove", action="store_true", help="quitar los pacientes importados de PRO-ACT")
    a = ap.parse_args()
    conn = db.connect()
    if a.remove:
        print(f"Quitados {remove(conn)} pacientes de PRO-ACT.")
        return 0
    if not (a.data_root / "raw").exists() or not any((a.data_root / "raw").glob("*.csv")):
        print(f"❌ No encuentro PRO-ACT en {a.data_root / 'raw'}")
        return 1
    pool = test_subjects(a.data_root)
    d = load.load_all(a.data_root / "raw")
    n = seed(conn, d, pool, a.n)
    m = predict.predict_all(conn, registry.load_active())
    print(f"✅ Añadidos {n} pacientes de PRO-ACT (de la prueba del modelo, origen «proact»). "
          f"Pronóstico recalculado para {m} pacientes. Reinicia la app.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
