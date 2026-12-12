"""
Base de datos local (SQLite) de la app: pacientes, visitas, predicciones y resultados.

Esquema en docs/08_arquitectura.md §2. La BD es un archivo local (`config.DB_PATH`)
y NO se sube a GitHub. Solo guardamos ALIAS, nunca nombres reales.

`history_to_frames` convierte la historia de un paciente al MISMO formato que
`load.py`, para que la app use exactamente las mismas funciones que el entrenamiento.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS patients (
    patient_id     INTEGER PRIMARY KEY,
    alias          TEXT UNIQUE NOT NULL,
    sex            TEXT CHECK (sex IN ('M', 'F')),
    birth_year     INTEGER,
    onset_date     TEXT,
    diagnosis_date TEXT,
    onset_site     TEXT CHECK (onset_site IN ('bulbar', 'espinal')),
    riluzole       INTEGER DEFAULT 0,
    height_cm      REAL,
    demo           INTEGER DEFAULT 0,
    created_at     TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS visits (
    visit_id    INTEGER PRIMARY KEY,
    patient_id  INTEGER NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    visit_date  TEXT NOT NULL,
    q1 INTEGER, q2 INTEGER, q3 INTEGER, q4 INTEGER, q5a INTEGER, q5b INTEGER,
    q6 INTEGER, q7 INTEGER, q8 INTEGER, q9 INTEGER,
    r1_dyspnea INTEGER, r2_orthopnea INTEGER, r3_resp_insufficiency INTEGER,
    fvc_pct     REAL,
    weight_kg   REAL,
    notes       TEXT,
    created_at  TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS predictions (
    pred_id            INTEGER PRIMARY KEY,
    visit_id           INTEGER NOT NULL REFERENCES visits(visit_id) ON DELETE CASCADE,
    model_version      TEXT,
    p_n_3m REAL, p_n_6m REAL, p_n_12m REAL,
    p_r_3m REAL, p_r_6m REAL, p_r_12m REAL,
    p_r_before_n       REAL,
    safe_window_months REAL,
    traffic_light      TEXT,
    top_factors_json   TEXT,
    created_at         TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS decisions (
    decision_id   INTEGER PRIMARY KEY,
    patient_id    INTEGER NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    decision_date TEXT NOT NULL,
    status        TEXT CHECK (status IN ('planteada', 'aceptada', 'pospuesta', 'rechazada', 'realizada')),
    until_date    TEXT,              -- «prefiere esperar hasta…»
    light         TEXT,              -- recomendación de Atempo cuando se decidió (para respetarla, #25)
    note          TEXT,
    created_at    TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS outcomes (
    outcome_id  INTEGER PRIMARY KEY,
    patient_id  INTEGER NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
    event_type  TEXT CHECK (event_type IN ('PEG', 'NIV', 'death')),
    event_date  TEXT NOT NULL,
    source      TEXT DEFAULT 'clinico',
    created_at  TEXT DEFAULT CURRENT_TIMESTAMP
);
"""

ITEMS = ["q1", "q2", "q3", "q4", "q5a", "q5b", "q6", "q7", "q8", "q9",
         "r1_dyspnea", "r2_orthopnea", "r3_resp_insufficiency"]


def connect(path=config.DB_PATH) -> sqlite3.Connection:
    """Abre (y crea si no existe) la BD con el esquema."""
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    if "origen" not in {r[1] for r in conn.execute("PRAGMA table_info(patients)")}:
        # «app» (creado en la app) o «proact» (importado de PRO-ACT: nunca sale hacia un LLM externo)
        conn.execute("ALTER TABLE patients ADD COLUMN origen TEXT DEFAULT 'app'")
        conn.commit()
    return conn


def _d(x) -> str | None:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    if isinstance(x, (date, datetime)):
        return x.strftime("%Y-%m-%d")
    return str(x)[:10]


# ── Escritura ─────────────────────────────────────────────────────────
def add_patient(conn: sqlite3.Connection, alias: str, sex: str | None = None, birth_year: int | None = None,
                onset_date=None, diagnosis_date=None, onset_site: str = "espinal", riluzole: bool = False,
                height_cm: float | None = None, demo: bool = False, origen: str = "app") -> int:
    """Crea un paciente y devuelve su id. Solo alias, nunca nombre real."""
    if not alias or not alias.strip():
        raise ValueError("El alias es obligatorio")
    cur = conn.execute(
        "INSERT INTO patients (alias, sex, birth_year, onset_date, diagnosis_date, onset_site, riluzole,"
        " height_cm, demo, origen) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (alias.strip(), sex, birth_year, _d(onset_date), _d(diagnosis_date), onset_site, int(bool(riluzole)),
         height_cm, int(demo), origen))
    conn.commit()
    return int(cur.lastrowid)


def validate_visit(conn: sqlite3.Connection, patient_id: int, fields: dict) -> list[str]:
    """Errores que impiden guardar la visita (lista vacía = todo bien)."""
    errors = []
    for k in ITEMS:
        v = fields.get(k)
        if v is not None and not (0 <= int(v) <= 4):
            errors.append(f"{k} debe estar entre 0 y 4")
    if fields.get("q5a") is not None and fields.get("q5b") is not None:
        errors.append("Rellenad solo uno de 5a (sin gastrostomía) o 5b (con gastrostomía)")
    if fields.get("q3") is None:
        errors.append("El ítem 3 (deglución) es obligatorio")
    last = conn.execute("SELECT MAX(visit_date) FROM visits WHERE patient_id=?", (patient_id,)).fetchone()[0]
    if last and _d(fields.get("visit_date")) and _d(fields["visit_date"]) <= last:
        errors.append(f"La fecha debe ser posterior a la última visita ({last})")
    return errors


def add_visit(conn: sqlite3.Connection, patient_id: int, **fields) -> int:
    """Guarda una visita (ALSFRS-R, FVC, peso) y devuelve su id. Valida antes."""
    errors = validate_visit(conn, patient_id, fields)
    if errors:
        raise ValueError("; ".join(errors))
    cols = ["visit_date"] + ITEMS + ["fvc_pct", "weight_kg", "notes"]
    vals = [_d(fields.get("visit_date"))] + [None if fields.get(k) is None else int(fields[k]) for k in ITEMS] \
        + [fields.get("fvc_pct"), fields.get("weight_kg"), fields.get("notes")]
    cur = conn.execute(f"INSERT INTO visits (patient_id, {', '.join(cols)}) VALUES (?, {', '.join('?' * len(cols))})",
                       [patient_id] + vals)
    conn.commit()
    return int(cur.lastrowid)


def add_outcome(conn: sqlite3.Connection, patient_id: int, event_type: str, event_date) -> int:
    """Registra lo que de verdad pasó (PEG, NIV, death). Alimenta el reentreno."""
    cur = conn.execute("INSERT INTO outcomes (patient_id, event_type, event_date) VALUES (?,?,?)",
                       (patient_id, event_type, _d(event_date)))
    conn.commit()
    return int(cur.lastrowid)


def _ensure_decisions(conn: sqlite3.Connection) -> None:
    """La tabla de decisiones llegó después: se crea si una conexión abierta antes no la tiene."""
    conn.execute(SCHEMA[SCHEMA.index("CREATE TABLE IF NOT EXISTS decisions"):].split(";")[0])


def add_decision(conn: sqlite3.Connection, patient_id: int, status: str, decision_date, until_date=None,
                 light: str | None = None, note: str | None = None) -> int:
    """#25 · Lo que se ha decidido sobre la gastrostomía. «realizada» también registra el evento PEG."""
    _ensure_decisions(conn)
    cur = conn.execute("INSERT INTO decisions (patient_id, decision_date, status, until_date, light, note)"
                       " VALUES (?,?,?,?,?,?)",
                       (patient_id, _d(decision_date), status, _d(until_date), light, (note or "").strip() or None))
    if status == "realizada":
        conn.execute("INSERT INTO outcomes (patient_id, event_type, event_date) VALUES (?,?,?)",
                     (patient_id, "PEG", _d(decision_date)))
    conn.commit()
    return int(cur.lastrowid)


def last_decisions(conn: sqlite3.Connection) -> pd.DataFrame:
    """La decisión más reciente de cada paciente."""
    _ensure_decisions(conn)
    return pd.read_sql_query("""
        SELECT * FROM (SELECT d.*, ROW_NUMBER() OVER (PARTITION BY patient_id
                       ORDER BY decision_date DESC, decision_id DESC) AS rn FROM decisions d) WHERE rn = 1""", conn)


def save_prediction(conn: sqlite3.Connection, visit_id: int, model_version: str, pred: dict) -> int:
    """Guarda una predicción con la versión del modelo que la hizo (trazabilidad).
    Si ya había una de esa visita con esa versión, la sustituye."""
    p = pred["prediction"]
    conn.execute("DELETE FROM predictions WHERE visit_id=? AND model_version=?", (visit_id, model_version))
    cur = conn.execute(
        "INSERT INTO predictions (visit_id, model_version, p_n_3m, p_n_6m, p_n_12m, p_r_3m, p_r_6m, p_r_12m,"
        " p_r_before_n, safe_window_months, traffic_light, top_factors_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (visit_id, model_version, p["p_n_3m"], p["p_n_6m"], p["p_n_12m"], p["p_r_3m"], p["p_r_6m"],
         p["p_r_12m"], p["p_r_before_n"], p["safe_window_months"], p["traffic_light"],
         json.dumps(pred.get("top_factors", {}), ensure_ascii=False)))
    conn.commit()
    return int(cur.lastrowid)


def delete_patient(conn: sqlite3.Connection, patient_id: int) -> None:
    conn.execute("DELETE FROM patients WHERE patient_id=?", (patient_id,))
    conn.commit()


# ── Lectura ───────────────────────────────────────────────────────────
def get_patient(conn: sqlite3.Connection, patient_id: int) -> dict:
    row = conn.execute("SELECT * FROM patients WHERE patient_id=?", (patient_id,)).fetchone()
    if row is None:
        raise KeyError(f"No existe el paciente {patient_id}")
    return dict(row)


def get_patient_history(conn: sqlite3.Connection, patient_id: int) -> dict:
    """Datos del paciente + visitas + resultados + predicciones."""
    _ensure_decisions(conn)
    q = lambda sql: pd.read_sql_query(sql, conn, params=(patient_id,))  # noqa: E731
    return {
        "patient": get_patient(conn, patient_id),
        "visits": q("SELECT * FROM visits WHERE patient_id=? ORDER BY visit_date"),
        "outcomes": q("SELECT * FROM outcomes WHERE patient_id=? ORDER BY event_date"),
        "decisions": q("SELECT * FROM decisions WHERE patient_id=? ORDER BY decision_date, decision_id"),
        "predictions": q("SELECT p.*, v.visit_date FROM predictions p JOIN visits v USING (visit_id)"
                         " WHERE v.patient_id=? ORDER BY v.visit_date, p.pred_id"),
    }


def list_patients(conn: sqlite3.Connection) -> pd.DataFrame:
    """Pacientes con su última visita y su último nivel de alerta, para la pantalla 📋."""
    return pd.read_sql_query("""
        WITH last_visit AS (
            SELECT patient_id, MAX(visit_date) AS last_visit, COUNT(*) AS n_visits
            FROM visits GROUP BY patient_id),
        last_pred AS (
            SELECT v.patient_id, p.*, ROW_NUMBER() OVER (PARTITION BY v.patient_id
                   ORDER BY v.visit_date DESC, p.pred_id DESC) AS rn
            FROM predictions p JOIN visits v USING (visit_id))
        SELECT pt.patient_id, pt.alias, pt.sex, pt.birth_year, pt.onset_site, pt.onset_date, pt.demo, pt.origen,
               lv.last_visit, lv.n_visits,
               lp.traffic_light, lp.p_n_6m, lp.p_r_6m, lp.p_r_before_n, lp.safe_window_months, lp.model_version
        FROM patients pt
        LEFT JOIN last_visit lv USING (patient_id)
        LEFT JOIN last_pred lp ON lp.patient_id = pt.patient_id AND lp.rn = 1
        ORDER BY pt.alias""", conn)


# ── Conversión al formato del modelo ──────────────────────────────────
def history_to_frames(history: dict, subject_id=None) -> dict[str, pd.DataFrame]:
    """Convierte la historia de un paciente de la BD al formato de `load.py`.

    `day` = días desde la PRIMERA visita (equivale al `*_Delta` de PRO-ACT).
    """
    p, v = history["patient"], history["visits"].copy()
    sid = subject_id if subject_id is not None else f"app-{p['patient_id']}"
    if v.empty:
        return {"alsfrs": pd.DataFrame(), "fvc": pd.DataFrame(), "weight": pd.DataFrame(),
                "patient": {}, "visit_ids": []}
    v["date"] = pd.to_datetime(v["visit_date"])
    t0 = v["date"].min()
    v["day"] = (v["date"] - t0).dt.days.astype(float)

    a = pd.DataFrame({"subject_id": sid, "day": v["day"]})
    for k in ["q1", "q2", "q3", "q4", "q5a", "q5b", "q6", "q7", "q8", "q9"]:
        a[k] = v[k].astype(float)
    a["r1"], a["r2"], a["r3"] = (v["r1_dyspnea"].astype(float), v["r2_orthopnea"].astype(float),
                                 v["r3_resp_insufficiency"].astype(float))
    a["q10_old"] = np.nan
    a["has_q5b"] = a["q5b"].notna()
    a["q5"] = a["q5a"].fillna(a["q5b"])
    a["revised"] = a["r3"].notna()
    a["bulbar"] = a[["q1", "q2", "q3"]].sum(axis=1, min_count=3)
    a["fine"] = a[["q4", "q5", "q6"]].sum(axis=1, min_count=3)
    a["gross"] = a[["q7", "q8", "q9"]].sum(axis=1, min_count=3)
    a["resp"] = a[["r1", "r2", "r3"]].sum(axis=1, min_count=3)
    a["dyspnea"] = a["r1"]
    a["total48"] = a["bulbar"] + a["fine"] + a["gross"] + a["resp"]

    fvc = pd.DataFrame({"subject_id": sid, "day": v["day"], "fvc_pct": v["fvc_pct"].astype(float)}).dropna()
    weight = pd.DataFrame({"subject_id": sid, "day": v["day"], "weight_kg": v["weight_kg"].astype(float),
                           "height_cm": p.get("height_cm")})
    rel = lambda d: (pd.to_datetime(d) - t0).days if d else np.nan  # noqa: E731
    patient = {
        "subject_id": sid,
        "age": (t0.year - p["birth_year"]) if p.get("birth_year") else np.nan,
        "male": {"M": 1.0, "F": 0.0}.get(p.get("sex"), np.nan),
        "bulbar_onset": 1.0 if p.get("onset_site") == "bulbar" else 0.0,
        "onset_day": rel(p.get("onset_date")),
        "diagnosis_day": rel(p.get("diagnosis_date")),
        "riluzole": float(p.get("riluzole") or 0),
        "died": False, "death_day": np.nan,
    }
    return {"alsfrs": a, "fvc": fvc, "weight": weight, "patient": patient,
            "visit_ids": v["visit_id"].tolist(), "dates": v["visit_date"].tolist(), "t0": t0}


def all_frames(conn: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    """Todos los pacientes de la BD en formato `load.py` (para reentrenar)."""
    parts = {"alsfrs": [], "fvc": [], "weight": [], "patients": [], "outcomes": []}
    for pid in pd.read_sql_query("SELECT patient_id FROM patients", conn)["patient_id"]:
        h = get_patient_history(conn, int(pid))
        f = history_to_frames(h)
        if f["alsfrs"].empty:
            continue
        parts["alsfrs"].append(f["alsfrs"])
        parts["fvc"].append(f["fvc"])
        parts["weight"].append(f["weight"])
        o = h["outcomes"].copy()
        o["subject_id"] = f["patient"]["subject_id"]
        o["day"] = (pd.to_datetime(o["event_date"]) - f["t0"]).dt.days.astype(float)
        pat = dict(f["patient"])
        d = o.loc[o["event_type"] == "death", "day"]
        if len(d):
            pat["died"], pat["death_day"] = True, float(d.min())
        parts["patients"].append(pd.DataFrame([pat]))
        parts["outcomes"].append(o[["subject_id", "event_type", "day"]])
    empty = {"outcomes": pd.DataFrame(columns=["subject_id", "event_type", "day"])}
    return {k: pd.concat(v, ignore_index=True) if v else empty.get(k, pd.DataFrame()) for k, v in parts.items()}


# ── Pacientes de demo (sintéticos) ────────────────────────────────────
def seed_from_synthetic(conn: sqlite3.Connection, n: int = config.SEED_DEMO_PATIENTS,
                        test_subjects: list | None = None, seed: int = 7) -> int:
    """Precarga `n` pacientes SINTÉTICOS (nunca de PRO-ACT) para la demo.

    Si se pasan `test_subjects` (pacientes que el modelo no vio al entrenar), se eligen
    entre ellos. Se incluyen pacientes en los que la respiración falla antes que la
    deglución, y se cortan sus visitas en un punto "actual" para que tenga sentido
    predecir. Las fechas se generan para que la última visita sea reciente.
    """
    from . import load
    syn = config.ROOT / "data" / "synthetic"
    a, f, w, pats = load.load_alsfrs(syn), load.load_fvc(syn), load.load_weight(syn), load.load_patients(syn)
    truth = pd.read_csv(syn / "_GROUND_TRUTH.csv").set_index("subject_id")
    rng = np.random.default_rng(seed)
    nvis = a.groupby("subject_id").size()
    pool = truth[(~truth["old_scale"]) & (truth.index.isin(nvis[nvis >= 5].index))]
    if test_subjects:
        pool = pool[pool.index.isin(test_subjects)]
    ev_first = pool["R_before_N"].fillna(False).astype(bool)
    r_first = pool[ev_first].sample(min(n // 3, ev_first.sum()), random_state=seed).index.tolist()
    rest = pool[~pool.index.isin(r_first)].sample(n - len(r_first), random_state=seed).index.tolist()
    chosen = r_first + rest
    rng.shuffle(chosen)

    today = date.today()
    pats = pats.set_index("subject_id")
    for i, sid in enumerate(chosen, 1):
        va = a[a["subject_id"] == sid]
        vf = f[f["subject_id"] == sid].set_index("day")["fvc_pct"]
        vw = w[w["subject_id"] == sid].set_index("day")
        last = va["day"].max()
        t0 = today - timedelta(days=int(last) + int(rng.integers(3, 25)))
        p = pats.loc[sid]
        height = vw["height_cm"].dropna().median() if len(vw) else None
        pid = add_patient(
            conn, alias=f"P-{i:03d}", sex="M" if p["male"] == 1 else "F",
            birth_year=int(t0.year - p["age"]),
            onset_date=t0 + timedelta(days=int(p["onset_day"])),
            diagnosis_date=t0 + timedelta(days=int(p["diagnosis_day"])),
            onset_site="bulbar" if p["bulbar_onset"] == 1 else "espinal",
            riluzole=bool(p["riluzole"] == 1), height_cm=float(height) if height else None, demo=True)
        for _, r in va.iterrows():
            day = r["day"]
            val = lambda x: None if pd.isna(x) else int(x)  # noqa: E731
            conn.execute(
                "INSERT INTO visits (patient_id, visit_date, q1,q2,q3,q4,q5a,q5b,q6,q7,q8,q9,"
                " r1_dyspnea, r2_orthopnea, r3_resp_insufficiency, fvc_pct, weight_kg)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (pid, _d(t0 + timedelta(days=int(day))), *[val(r[k]) for k in
                 ["q1", "q2", "q3", "q4", "q5a", "q5b", "q6", "q7", "q8", "q9", "r1", "r2", "r3"]],
                 float(vf.get(day)) if day in vf.index else None,
                 float(vw.loc[day, "weight_kg"]) if day in vw.index and pd.notna(vw.loc[day, "weight_kg"]) else None))
    conn.commit()
    return len(chosen)
