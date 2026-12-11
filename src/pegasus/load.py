"""
Paso 1a · Carga y limpieza de tablas.

Lee las tablas de PRO-ACT (o las sintéticas, con el mismo formato) y las deja
limpias con un eje temporal común: `day` = días desde el inicio del ensayo
(los `*_Delta` de PRO-ACT). Todo lo demás se calcula a partir de ahí.

Los nombres de archivo y de columna del PRO-ACT real pueden variar entre
versiones: por eso buscamos los archivos por palabras clave y aceptamos
varios alias de columna. Si algo no cuadra, `python tools/check_data.py`
enseña qué columnas hay (solo nombres, nunca valores).
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

# Ítems de la ALSFRS-R con los nombres de PRO-ACT → nombre corto interno
ITEM_COLUMNS = {
    "Q1_Speech": "q1",
    "Q2_Salivation": "q2",
    "Q3_Swallowing": "q3",
    "Q4_Handwriting": "q4",
    "Q5a_Cutting_without_Gastrostomy": "q5a",
    "Q5b_Cutting_with_Gastrostomy": "q5b",
    "Q6_Dressing_and_Hygiene": "q6",
    "Q7_Turning_in_Bed": "q7",
    "Q8_Walking": "q8",
    "Q9_Climbing_Stairs": "q9",
    "Q10_Respiratory": "q10_old",          # ítem respiratorio de la escala ANTIGUA
    "R_1_Dyspnea": "r1",
    "R_2_Orthopnea": "r2",
    "R_3_Respiratory_Insufficiency": "r3",
}

# Palabras clave para encontrar cada archivo si el nombre exacto no existe
FILE_KEYWORDS = {
    "alsfrs": ["alsfrs"],
    "fvc": ["fvc", "forced"],
    "vitals": ["vital"],
    "demographics": ["demograph"],
    "history": ["alshistory", "als_history", "history"],
    "death": ["death"],
    "riluzole": ["riluzole"],
}

ID_ALIASES = ["subject_id", "Subject_ID", "SubjectID", "subjectid", "SUBJECT_ID"]


# ── Utilidades ────────────────────────────────────────────────────────
def _find_file(name: str, data_dir: Path) -> Path:
    exact = data_dir / config.FILES[name]
    if exact.exists():
        return exact
    candidates = sorted(p for p in data_dir.rglob("*") if p.suffix.lower() in {".csv", ".txt"})
    for kw in FILE_KEYWORDS[name]:
        for p in candidates:
            stem = re.sub(r"[^a-z]", "", p.stem.lower())
            if kw.replace("_", "") in stem:
                return p
    raise FileNotFoundError(
        f"No encuentro la tabla '{name}' en {data_dir}. "
        f"Esperaba {config.FILES[name]} o un archivo cuyo nombre contenga {FILE_KEYWORDS[name]}."
    )


def _col(df: pd.DataFrame, *names: str) -> str | None:
    """Devuelve el primer nombre de columna que exista (sin distinguir mayúsculas)."""
    lower = {c.lower(): c for c in df.columns}
    for n in names:
        if n.lower() in lower:
            return lower[n.lower()]
    return None


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def load_table(name: str, data_dir: Path | None = None) -> pd.DataFrame:
    """Lee una tabla por su nombre lógico (claves de `config.FILES`) y normaliza el id."""
    data_dir = Path(data_dir or config.DATA_DIR)
    df = pd.read_csv(_find_file(name, data_dir), low_memory=False)
    idc = _col(df, *ID_ALIASES)
    if idc is None:
        raise KeyError(f"La tabla '{name}' no tiene columna de paciente ({ID_ALIASES}).")
    df = df.rename(columns={idc: "subject_id"})
    return df


# ── ALSFRS(-R) ────────────────────────────────────────────────────────
def load_alsfrs(data_dir: Path | None = None) -> pd.DataFrame:
    """Una fila por visita, con ítems con nombre corto y subescalas.

    Columnas de salida:
      subject_id, day, q1..q9, q5 (5a o 5b), has_q5b, q10_old, r1, r2, r3, revised,
      bulbar (1-3), fine (4-6), gross (7-9), resp (10-12, solo escala revisada),
      dyspnea (r1, o el ítem 10 antiguo), total48 (escala 0-48 comparable).

    Escala antigua (ALSFRS, 10 ítems, 0-40): no tiene r1-r3 → `revised=False`,
    `resp` = NaN y `total48` = total antiguo × 48/40 (aproximación documentada).
    """
    a = load_table("alsfrs", data_dir)
    dc = _col(a, "ALSFRS_Delta", "Delta", "day")
    a = a.rename(columns={dc: "day"})
    a["day"] = _num(a["day"])
    a = a.rename(columns={k: v for k, v in ITEM_COLUMNS.items() if k in a.columns})
    for c in ITEM_COLUMNS.values():
        a[c] = _num(a[c]) if c in a.columns else np.nan
        a.loc[(a[c] < 0) | (a[c] > 4), c] = np.nan           # valores imposibles

    a["has_q5b"] = a["q5b"].notna()
    a["q5"] = a["q5a"].fillna(a["q5b"])
    a["revised"] = a["r3"].notna()

    a["bulbar"] = a[["q1", "q2", "q3"]].sum(axis=1, min_count=3)
    a["fine"] = a[["q4", "q5", "q6"]].sum(axis=1, min_count=3)
    a["gross"] = a[["q7", "q8", "q9"]].sum(axis=1, min_count=3)
    a["resp"] = a[["r1", "r2", "r3"]].sum(axis=1, min_count=3)
    a["dyspnea"] = a["r1"].fillna(a["q10_old"])

    motor9 = a["bulbar"] + a["fine"] + a["gross"]
    a["total48"] = np.where(a["revised"], motor9 + a["resp"], (motor9 + a["q10_old"]) * 48 / 40)

    a = a.dropna(subset=["day", "q3"])
    a = a.sort_values(["subject_id", "day"]).drop_duplicates(["subject_id", "day"], keep="last")
    keep = ["subject_id", "day", "q1", "q2", "q3", "q4", "q5", "q5a", "q5b", "has_q5b", "q6", "q7",
            "q8", "q9", "q10_old", "r1", "r2", "r3", "revised", "bulbar", "fine", "gross", "resp",
            "dyspnea", "total48"]
    return a[keep].reset_index(drop=True)


# ── FVC ───────────────────────────────────────────────────────────────
def load_fvc(data_dir: Path | None = None) -> pd.DataFrame:
    """Una fila por medición: subject_id, day, fvc_pct (mejor de los intentos)."""
    f = load_table("fvc", data_dir)
    dc = _col(f, "Forced_Vital_Capacity_Delta", "FVC_Delta", "Delta")
    f = f.rename(columns={dc: "day"})
    f["day"] = _num(f["day"])
    pct_cols = [c for c in f.columns if re.search(r"pct.*normal|percent", c, re.I)]
    f["fvc_pct"] = f[pct_cols].apply(_num).max(axis=1) if pct_cols else np.nan
    f.loc[(f["fvc_pct"] < 5) | (f["fvc_pct"] > 200), "fvc_pct"] = np.nan
    f = f.dropna(subset=["day", "fvc_pct"])
    f = f.groupby(["subject_id", "day"], as_index=False)["fvc_pct"].max()
    return f.sort_values(["subject_id", "day"]).reset_index(drop=True)


# ── Peso ──────────────────────────────────────────────────────────────
def load_weight(data_dir: Path | None = None) -> pd.DataFrame:
    """Una fila por medición: subject_id, day, weight_kg, height_cm.

    Convierte libras y pulgadas si la columna de unidades lo indica, y descarta
    valores imposibles (peso fuera de 25-250 kg, talla fuera de 120-220 cm).
    """
    v = load_table("vitals", data_dir)
    dc = _col(v, "Vital_Signs_Delta", "Delta")
    v = v.rename(columns={dc: "day"})
    v["day"] = _num(v["day"])
    wc, hc = _col(v, "Weight", "weight_kg"), _col(v, "Height", "height_cm")
    v["weight_kg"] = _num(v[wc]) if wc else np.nan
    v["height_cm"] = _num(v[hc]) if hc else np.nan
    wu, hu = _col(v, "Weight_Units"), _col(v, "Height_Units")
    if wu:
        lb = v[wu].astype(str).str.contains("lb|pound", case=False)
        v.loc[lb, "weight_kg"] = v.loc[lb, "weight_kg"] * 0.4536
    if hu:
        inch = v[hu].astype(str).str.contains("in", case=False)
        v.loc[inch, "height_cm"] = v.loc[inch, "height_cm"] * 2.54
    v.loc[~v["weight_kg"].between(25, 250), "weight_kg"] = np.nan
    v.loc[~v["height_cm"].between(120, 220), "height_cm"] = np.nan
    v = v.dropna(subset=["day"])
    v = v.groupby(["subject_id", "day"], as_index=False)[["weight_kg", "height_cm"]].mean()
    return v.sort_values(["subject_id", "day"]).reset_index(drop=True)


# ── Pacientes ─────────────────────────────────────────────────────────
def _first_valid(df: pd.DataFrame, col: str) -> pd.Series:
    return df.dropna(subset=[col]).groupby("subject_id")[col].first()


def load_patients(data_dir: Path | None = None) -> pd.DataFrame:
    """Una fila por paciente:

    subject_id, age (al inicio del ensayo), male, bulbar_onset, onset_day,
    diagnosis_day, riluzole, died, death_day.

    PRO-ACT guarda la historia de ELA en varias filas por paciente: nos quedamos
    con el primer valor no vacío de cada campo.
    """
    d = load_table("demographics", data_dir)
    agec = _col(d, "Age")
    d["age"] = _num(d[agec]) if agec else np.nan
    dobc = _col(d, "Date_of_Birth")
    if dobc:  # en PRO-ACT la fecha de nacimiento es un delta negativo en días
        d["age"] = d["age"].fillna(-_num(d[dobc]) / 365.25)
    sexc = _col(d, "Sex", "Gender")
    if sexc:
        sex = d[sexc].astype(str).str.lower()
        d["male"] = np.where(d[sexc].isna(), np.nan, sex.str.startswith("m").astype(float))
    else:
        d["male"] = np.nan
    pats = pd.DataFrame({"age": _first_valid(d, "age"), "male": _first_valid(d, "male")})

    h = load_table("history", data_dir)
    sc = _col(h, "Site_of_Onset", "Site_of_Onset___Bulbar")
    if sc:
        site = h[sc].astype(str).str.lower()
        h["bulbar_onset"] = np.where(h[sc].isna(), np.nan, site.str.contains("bulbar").astype(float))
    else:
        h["bulbar_onset"] = np.nan
    oc, dgc = _col(h, "Onset_Delta"), _col(h, "Diagnosis_Delta")
    h["onset_day"] = _num(h[oc]) if oc else np.nan
    h["diagnosis_day"] = _num(h[dgc]) if dgc else np.nan
    for c in ["bulbar_onset", "onset_day", "diagnosis_day"]:
        pats = pats.join(_first_valid(h, c), how="outer")

    de = load_table("death", data_dir)
    diedc, ddc = _col(de, "Subject_Died"), _col(de, "Death_Days")
    de["died"] = de[diedc].astype(str).str.lower().str.startswith("y").astype(float) if diedc else 0.0
    de["death_day"] = _num(de[ddc]) if ddc else np.nan
    de.loc[de["died"] == 0, "death_day"] = np.nan
    pats = pats.join(de.groupby("subject_id")[["died"]].max(), how="left")
    pats = pats.join(_first_valid(de, "death_day"), how="left")

    try:
        r = load_table("riluzole", data_dir)
        rc = _col(r, "Subject_used_Riluzole")
        r["riluzole"] = r[rc].astype(str).str.lower().str.startswith("y").astype(float)
        pats = pats.join(r.groupby("subject_id")[["riluzole"]].max(), how="left")
    except FileNotFoundError:
        pats["riluzole"] = np.nan

    pats["died"] = pats["died"].fillna(0).astype(bool)
    pats.index.name = "subject_id"
    return pats.reset_index()


def load_all(data_dir: Path | None = None) -> dict[str, pd.DataFrame]:
    """Todas las tablas limpias de una vez."""
    return {
        "alsfrs": load_alsfrs(data_dir),
        "fvc": load_fvc(data_dir),
        "weight": load_weight(data_dir),
        "patients": load_patients(data_dir),
    }
