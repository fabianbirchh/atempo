"""
Agenda del médico: citas de los pacientes y resumen del día.

Las citas viven en la misma BD local (tabla `appointments`, creada aquí para no
tocar src/pegasus/db.py). Con los pacientes de demo se genera una agenda de
ejemplo según la urgencia de cada uno.

El resumen del día se redacta con plantillas o, si hay LLM configurado (Gemini u
Ollama), con el LLM, que solo recibe el JSON de la agenda (alias, hora, nivel de alerta
y cifras del modelo) y no puede inventar números: se comprueba con
narrator.numbers_match y, si falla, se usan las plantillas.
"""
from __future__ import annotations

import json
import os
import random
from datetime import date, datetime, timedelta

import pandas as pd

from pegasus import config, explain, narrator

SLOTS = [f"{h:02d}:{m:02d}" for h in range(9, 14) for m in (0, 30)]
SEED_VERSION = "3"
# Visitas de otros especialistas de la unidad (las ve la persona en su vista; la agenda del neurólogo, no)
OTHER_KINDS = ("Nutrición", "Neumología", "Enfermería")   # si cambia, cambiar también NEURO_SQL
NEURO_SQL = "kind NOT IN ('Nutrición','Neumología','Enfermería')"
SPECIALISTS_VERSION = "1"
PRIORITY = {"rojo": 0, "amarillo": 1, "gris": 2, "verde": 3}


def ensure_table(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS appointments (
        appt_id    INTEGER PRIMARY KEY,
        patient_id INTEGER NOT NULL REFERENCES patients(patient_id) ON DELETE CASCADE,
        day        TEXT NOT NULL,
        time       TEXT NOT NULL,
        kind       TEXT DEFAULT 'Revisión',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        demo       INTEGER DEFAULT 0)""")
    cols = {r[1] for r in conn.execute("PRAGMA table_info(appointments)")}
    if "demo" not in cols:   # BD anterior: todas sus citas venían de la agenda de demo
        conn.execute("ALTER TABLE appointments ADD COLUMN demo INTEGER DEFAULT 0")
        conn.execute("UPDATE appointments SET demo=1")
    conn.commit()


def _workdays(start: date, n: int) -> list[date]:
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def seed_demo(conn, patients: pd.DataFrame, today: date | None = None) -> None:
    """Agenda de ejemplo: hoy los más urgentes; el resto, más tarde cuanto menos urgentes."""
    ensure_table(conn)
    today = today or date.today()
    # Agenda de DEMO: se regenera cada día para que «hoy» siempre tenga consulta. Solo se borran las citas
    # de demo (demo=1): las que crea el equipo (Nueva cita, la próxima revisión al guardar una visita) se quedan.
    tag = f"{SEED_VERSION}:{today.isoformat()}"
    conn.execute("CREATE TABLE IF NOT EXISTS agenda_meta (k TEXT PRIMARY KEY, v TEXT)")
    row = conn.execute("SELECT v FROM agenda_meta WHERE k='seed'").fetchone()
    if row and row[0] == tag:
        return
    conn.execute("DELETE FROM appointments WHERE demo=1")
    conn.execute("INSERT OR REPLACE INTO agenda_meta (k, v) VALUES ('seed', ?)", (tag,))
    conn.execute("DELETE FROM agenda_meta WHERE k='seed_esp'")   # que se vuelvan a poner las de otros especialistas
    rng = random.Random(7)
    p = patients.copy()
    if "origen" in p:
        p = p[p["origen"].fillna("app") != "proact"]        # seguimiento cerrado: no vienen a consulta
    p["prio"] = p["traffic_light"].map(PRIORITY).fillna(4)
    p = p.sort_values(["prio", "safe_window_months"], na_position="last")
    team = conn.execute(f"SELECT patient_id, day, time FROM appointments WHERE {NEURO_SQL}").fetchall()
    taken: set[tuple[str, str]] = {(d_, t_) for _, d_, t_ in team}                # no pisar las citas del equipo
    p = p[~p["patient_id"].isin({pid_ for pid_, d_, _ in team if d_ >= today.isoformat()})]   # ya tienen cita

    def book(pid, d: date, kind: str):
        free = [s for s in SLOTS if (d.isoformat(), s) not in taken]
        if not free:
            return
        s = rng.choice(free)
        taken.add((d.isoformat(), s))
        conn.execute("INSERT INTO appointments (patient_id, day, time, kind, demo) VALUES (?,?,?,?,1)",
                     (int(pid), d.isoformat(), s, kind))

    # Hoy: los rojos y algunos amarillos/verdes, para que la consulta de hoy sea realista
    reds = p[p["traffic_light"] == "rojo"]
    others = p[p["traffic_light"] != "rojo"]
    todays = pd.concat([reds.head(3), others[others["traffic_light"] == "amarillo"].head(2),
                        others[others["traffic_light"] == "verde"].head(1)])
    for pid in todays["patient_id"]:
        book(pid, today, "Revisión")
    rest = p[~p["patient_id"].isin(todays["patient_id"])]
    horizon = {"rojo": (1, 5), "amarillo": (3, 20), "gris": (10, 40), "verde": (15, 60)}
    days = _workdays(today + timedelta(days=1), 60)
    for _, r in rest.iterrows():
        lo, hi = horizon.get(r["traffic_light"], (10, 40))
        book(r["patient_id"], days[min(rng.randint(lo, hi), len(days) - 1)], "Revisión")
    conn.commit()


def seed_specialists(conn, patients: pd.DataFrame, today: date | None = None) -> None:
    """Unidad multidisciplinar (demo): cada paciente tiene también visitas con otros especialistas, desde mañana.
    Con sonda: enfermería (cuidado de la sonda) y neumología; sin sonda: nutrición y neumología.
    Solo toca las citas de esos especialistas: las de neurología (y las que haya creado el equipo) no se borran."""
    ensure_table(conn)
    today = today or date.today()
    tag = f"{SPECIALISTS_VERSION}:{today.isoformat()}"
    conn.execute("CREATE TABLE IF NOT EXISTS agenda_meta (k TEXT PRIMARY KEY, v TEXT)")
    row = conn.execute("SELECT v FROM agenda_meta WHERE k='seed_esp'").fetchone()
    if row and row[0] == tag:
        return
    conn.execute(f"DELETE FROM appointments WHERE demo=1 AND kind IN ({','.join('?' * len(OTHER_KINDS))})", OTHER_KINDS)
    conn.execute("INSERT OR REPLACE INTO agenda_meta (k, v) VALUES ('seed_esp', ?)", (tag,))
    rng = random.Random(11)
    p = patients.copy()
    if "origen" in p:
        p = p[p["origen"].fillna("app") != "proact"]
    days = _workdays(today + timedelta(days=1), 60)
    taken: set[tuple[str, str]] = set()    # otra consulta: no ocupa los huecos de neurología
    extra = {"rojo": (("Nutrición", 2, 10), ("Neumología", 5, 15)),
             "amarillo": (("Nutrición", 4, 20), ("Neumología", 10, 30)),
             "verde": (("Nutrición", 15, 45), ("Neumología", 25, 59)),
             "gris": (("Enfermería", 3, 20), ("Neumología", 10, 40))}
    for _, r in p.sort_values("patient_id").iterrows():
        for kind, lo, hi in extra.get(r["traffic_light"], extra["verde"]):
            d = days[min(rng.randint(lo, hi), len(days) - 1)].isoformat()
            free = [s_ for s_ in SLOTS if (d, s_) not in taken]
            if free:
                t = rng.choice(free)
                taken.add((d, t))
                conn.execute("INSERT INTO appointments (patient_id, day, time, kind, demo) VALUES (?,?,?,?,1)",
                             (int(r["patient_id"]), d, t, kind))
    conn.commit()


def add(conn, patient_id: int, day: date, time: str, kind: str = "Revisión") -> None:
    ensure_table(conn)
    conn.execute("INSERT INTO appointments (patient_id, day, time, kind) VALUES (?,?,?,?)",
                 (int(patient_id), day.isoformat(), time, kind))
    conn.commit()


def delete(conn, appt_id: int) -> None:
    conn.execute("DELETE FROM appointments WHERE appt_id=?", (int(appt_id),))
    conn.commit()


def between(conn, d0: date, d1: date, patients: pd.DataFrame, all_kinds: bool = False) -> pd.DataFrame:
    """Citas entre dos días. Por defecto solo las de neurología (la agenda del médico); `all_kinds` para la
    vista de la persona, que ve también nutrición, neumología y enfermería."""
    ensure_table(conn)
    a = pd.read_sql_query("SELECT appt_id, patient_id, day, time, kind, created_at FROM appointments "
                          "WHERE day BETWEEN ? AND ? ORDER BY day, time",
                          conn, params=(d0.isoformat(), d1.isoformat()))
    if not all_kinds and len(a):
        a = a[~a["kind"].isin(OTHER_KINDS)]
    if a.empty:
        return a.assign(alias=[], traffic_light=[])
    return a.merge(patients, on="patient_id", how="left")


# ── Resumen del día ───────────────────────────────────────────────────
ACTION_SHORT = {
    "rojo": "plantear la gastrostomía en esta visita",
    "amarillo": "abrir la conversación sobre la gastrostomía y revisar en ≤ 3 meses",
    "verde": "seguimiento habitual",
    "gris": "ya con sonda: revisar manejo y respiración",
}


def _pct(x) -> int | None:
    return None if x is None or pd.isna(x) else int(round(100 * float(x)))


def day_payload(day_df: pd.DataFrame, snapshot: pd.DataFrame) -> dict:
    d = day_df.merge(snapshot, on="patient_id", how="left") if len(day_df) else day_df
    d = d.assign(prio=d["traffic_light"].map(PRIORITY).fillna(4)).sort_values(["prio", "time"])
    visits = []
    for _, r in d.iterrows():
        w = r.get("safe_window_months")
        visits.append({
            "hora": r["time"], "paciente": r["alias"], "nivel_alerta": r["traffic_light"],
            "que_hacer": ACTION_SHORT.get(r["traffic_light"], "revisión"),
            "riesgo_sonda_6m_pct": _pct(r.get("p_n_6m")), "riesgo_vni_6m_pct": _pct(r.get("p_r_6m")),
            "respiracion_antes_pct": _pct(r.get("p_r_before_n")),
            "ventana_segura_meses": None if w is None or pd.isna(w) else int(round(float(w))),
            "ya_con_vni": bool(w == 0) if w is not None and not pd.isna(w) else False,
            "alsfrs_r": None if pd.isna(r.get("alsfrs")) else int(r["alsfrs"]),
            "cambio_alsfrs": None if pd.isna(r.get("alsfrs_delta")) else int(r["alsfrs_delta"]),
            "fvc_pct": None if pd.isna(r.get("fvc")) else int(round(r["fvc"])),
        })
    return {"n_visitas": len(visits),
            "n_rojo": sum(v["nivel_alerta"] == "rojo" for v in visits),
            "n_amarillo": sum(v["nivel_alerta"] == "amarillo" for v in visits),
            "visitas": visits}


def _template(pl: dict) -> str:
    if not pl["n_visitas"]:
        return "No tienes visitas programadas este día."
    head = f"**Tienes {pl['n_visitas']} visitas.**"
    if pl["n_rojo"]:
        head += (f" {pl['n_rojo']} {'requiere' if pl['n_rojo'] == 1 else 'requieren'} hablar de la "
                 f"gastrostomía: empieza por {'ese paciente' if pl['n_rojo'] == 1 else 'ellos'}.")
    elif pl["n_amarillo"]:
        head += " Ninguna urgente, pero conviene abrir la conversación sobre la gastrostomía en algunas."
    else:
        head += " Ninguna requiere decidir sobre la gastrostomía hoy."
    lines = [head, ""]
    for v in pl["visitas"]:
        extra = []
        if v["ya_con_vni"]:
            extra.append("ya usa VNI")
        elif v["ventana_segura_meses"] is not None:
            extra.append(f"ventana segura ≈ {v['ventana_segura_meses']} meses")
        if v["riesgo_sonda_6m_pct"] is not None:
            extra.append(f"sonda a 6 m {v['riesgo_sonda_6m_pct']} %")
        if v["cambio_alsfrs"] is not None and v["cambio_alsfrs"] <= -3:
            extra.append(f"ALSFRS-R {v['cambio_alsfrs']:+d} desde la última visita")
        if v["fvc_pct"] is not None and v["fvc_pct"] < 50:
            extra.append(f"FVC {v['fvc_pct']} %")
        lines.append(f"- **{v['hora']} · {v['paciente']}**: {v['que_hacer']}"
                     + (f" ({', '.join(extra)})" if extra else "") + ".")
    lines += ["", "_Resumen orientativo a partir del modelo: la decisión es del equipo médico._"]
    return "\n".join(lines)


SYSTEM = """Eres el asistente de un neurólogo de una unidad de ELA. Redacta en castellano un resumen breve
de su consulta del día a partir del JSON. Reglas: usa SOLO la información del JSON, sin añadir cifras,
diagnósticos ni tratamientos. Empieza con una frase sobre cuántas visitas hay y cuáles son prioritarias.
Después, una línea por paciente ordenada por prioridad, con la hora, el alias y qué hacer. Máximo 170 palabras.
Termina recordando que la decisión es del equipo médico."""


def briefing(pl: dict, local_only: bool = False) -> tuple[str, str]:
    """(texto, proveedor). Con LLM si está configurado; si no o si falla, plantillas.
    `local_only`: hay pacientes de PRO-ACT en la consulta → nada sale hacia un LLM externo."""
    provider = config.LLM_PROVIDER
    if local_only and provider == "gemini":
        return _template(pl), "plantillas (hay pacientes de PRO-ACT: no se envían a un LLM externo)"
    if provider in ("gemini", "ollama") and pl["n_visitas"]:
        try:
            user = "JSON de la consulta de hoy:\n" + json.dumps(pl, ensure_ascii=False, indent=1)
            if provider == "gemini":
                from google import genai
                from google.genai import types
                client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
                text = client.models.generate_content(
                    model=config.GEMINI_MODEL, contents=user,
                    config=types.GenerateContentConfig(system_instruction=SYSTEM, temperature=0.2,
                                                       max_output_tokens=700)).text or ""
            else:
                import requests
                r = requests.post(f"{config.OLLAMA_URL}/api/chat", timeout=90, json={
                    "model": config.OLLAMA_MODEL, "stream": False, "options": {"temperature": 0.2},
                    "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]})
                r.raise_for_status()
                text = r.json()["message"]["content"]
            text = text.strip()
            if text and narrator.numbers_match(text.replace(":", " "), pl):
                return text, provider
            return _template(pl), "plantillas (el LLM añadió cifras que no estaban)"
        except Exception as e:  # noqa: BLE001
            return _template(pl), f"plantillas ({provider} no disponible: {type(e).__name__})"
    return _template(pl), "plantillas"


def month_events(conn, first: date, last: date, patients: pd.DataFrame, today: date) -> pd.DataFrame:
    """Eventos del calendario: visitas ya hechas (tabla visits) + citas futuras (appointments)."""
    ensure_table(conn)
    v = pd.read_sql_query("SELECT patient_id, visit_date AS day FROM visits WHERE visit_date BETWEEN ? AND ?",
                          conn, params=(first.isoformat(), min(last, today - timedelta(days=1)).isoformat()))
    v = v.assign(time="", kind="Visita realizada", past=True, appt_id=None)
    a = pd.read_sql_query("SELECT appt_id, patient_id, day, time, kind FROM appointments WHERE day BETWEEN ? AND ? "
                          "AND kind NOT IN ('Nutrición','Neumología','Enfermería')",
                          conn, params=(first.isoformat(), last.isoformat()))
    a = a.assign(past=a["day"] < today.isoformat())
    # Una cita con su visita ya registrada ese día cuenta como hecha
    done = pd.read_sql_query("SELECT DISTINCT patient_id, visit_date AS day FROM visits WHERE visit_date BETWEEN ? AND ?",
                             conn, params=(first.isoformat(), last.isoformat())).assign(_done=True)
    a = a.merge(done, on=["patient_id", "day"], how="left")
    a = a.assign(done=a["_done"].eq(True))
    a = a.assign(past=a["past"] | a["done"])
    a = a.drop(columns="_done")
    v = v[~v.set_index(["patient_id", "day"]).index.isin(a.set_index(["patient_id", "day"]).index)]
    ev = pd.concat([v, a], ignore_index=True)
    if ev.empty:
        return ev.assign(alias=[], traffic_light=[])
    return ev.merge(patients[["patient_id", "alias", "traffic_light"]], on="patient_id", how="left")


def book_next(conn, patient_id: int, day: date, kind: str = "Revisión") -> tuple[date, str] | None:
    """Cita en el primer hueco libre a partir de `day` (días laborables, de 9:00 a 13:30)."""
    ensure_table(conn)
    d = day
    for _ in range(30):
        if d.weekday() < 5:
            taken = {r[0] for r in conn.execute("SELECT time FROM appointments WHERE day=? AND kind NOT IN ('Nutrición','Neumología','Enfermería')",
                                                 (d.isoformat(),))}
            free = [s for s in SLOTS if s not in taken]
            if free:
                add(conn, patient_id, d, free[0], kind)
                return d, free[0]
        d += timedelta(days=1)
    return None
