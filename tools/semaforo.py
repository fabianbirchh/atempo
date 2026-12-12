"""
Nivel de alerta con dos umbrales: elige el AMARILLO en entrenamiento y mide el nivel de alerta en prueba.

  🔴 Rojo     relación de daños (4:1 → 20 %): «es el momento de plantear la gastrostomía».
  🟡 Amarillo el umbral más alto con el que rojo + amarillo detecta ≥ 90 % de quienes
              necesitarán sonda en 6 meses (elegido en ENTRENAMIENTO): «que no se escape nadie».

Guarda el umbral amarillo en el modelo (metrics.json → thresholds.N_6m_yellow), que la ficha
usa sola, y escribe reports/semaforo_proact.md (o _synthetic) (solo cifras agregadas).

Uso:  python tools/semaforo.py --data raw [--version vN] [--target 0.90]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pegasus import config, evaluate as E, features, registry, retrain, semaforo as S  # noqa: E402


def pct(x):
    return "—" if x is None or not np.isfinite(x) else f"{100 * x:.0f} %"


def fmt_table(ev: dict) -> str:
    t = S.table(ev)
    for c in ("% rojo", "% amarillo", "% verde"):
        t[c] = t[c].map(lambda v: f"{v:.0f} %")
    for c in ("detecta (rojo)", "detecta (rojo + amarillo)", "aciertan los rojos", "verde sin sonda a 6 m"):
        t[c] = t[c].map(pct)
    return t.to_markdown(index=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=config.DATA_SOURCE)
    ap.add_argument("--version", default=None)
    ap.add_argument("--target", type=float, default=S.TARGET_SENSITIVITY_YELLOW)
    args = ap.parse_args()

    version = args.version or registry.active_version()
    model, metrics, _ = registry.load_version(version)
    print(f"Modelo {version} · datos {args.data}")
    lm = retrain.landmarks_for_source(args.data)
    train, test = features.patient_split(lm)
    c_train, c_test = S.components(model, train), S.components(model, test)

    thr_red = config.threshold_from_harm(metrics.get("harm_ratio", config.HARM_RATIO))
    thr_yellow = S.choose_yellow(train, c_train, thr_red, args.target)
    if not np.isfinite(thr_yellow):
        thr_yellow = thr_red / 2
    print(f"  rojo {thr_red:.3f} · amarillo (elegido en entrenamiento) {thr_yellow:.3f}")

    before = S.evaluate(test, c_test, thr_red, thr_red / 2, S.lights_v1(c_test, thr_red))   # nivel de alerta anterior
    after = S.evaluate(test, c_test, thr_red, thr_yellow)
    train_ev = S.evaluate(train, c_train, thr_red, thr_yellow)

    # Barrido de la relación de daños (solo el rojo), para la discusión clínica
    sweep = []
    for r in (2, 3, 4, 6, 9):
        u = config.threshold_from_harm(r)
        g = S.evaluate(test, c_test, u, min(thr_yellow, u))["grupos"]["Todos"]
        sweep.append({"llegar tarde es… veces peor": f"{r}:1", "umbral rojo": f"{100 * u:.0f} %",
                      "% visitas en rojo": f"{g['%_rojo']:.0f} %", "detecta (rojo)": pct(g["sens_rojo"]),
                      "aciertan los rojos": pct(g["vpp_rojo"])})

    # Curva de decisión: ¿en qué umbrales aporta el modelo frente a «todos» y «nadie»?
    p6 = pd.Series(c_test["p_n6"].to_numpy(), index=test.index)
    dc = E.decision_curve(test, p6, "N", 6, thresholds=np.round(np.arange(0.02, 0.41, 0.02), 2))
    dc["aporta"] = (dc["modelo"] > dc["todos"]) & (dc["modelo"] > 0)
    useful = dc.loc[dc["aporta"], "umbral"]
    rng = (float(useful.min()), float(useful.max())) if len(useful) else (np.nan, np.nan)
    for u in (thr_yellow, thr_red):
        row = dc.iloc[(dc["umbral"] - u).abs().argmin()]
        print(f"  curva de decisión en {u:.2f}: modelo {row['modelo']:.4f} · todos {row['todos']:.4f}")

    print(fmt_table(after))

    # Guardar en el modelo
    metrics.setdefault("thresholds", {})["N_6m_yellow"] = thr_yellow
    metrics["thresholds"]["N_6m_yellow_target"] = args.target
    metrics["semaforo"] = {"test": after, "test_anterior": before, "train": train_ev,
                           "decision_curve_useful": rng}
    registry._write(registry._dir() / version / "metrics.json", metrics)

    g, g0 = after["grupos"], before["grupos"]
    md = f"""# Nivel de alerta con dos umbrales · modelo {version} · datos: {args.data}

Cada color tiene una misión:

| Color | Misión | Regla (riesgo de sonda a 6 meses y ventana segura) |
|---|---|---|
| 🔴 Rojo | **Actuar**: plantear la gastrostomía | riesgo ≥ **{100 * thr_red:.0f} %** (llegar tarde es {metrics.get('harm_ratio', config.HARM_RATIO):g} veces peor que adelantarse) o ventana ≤ {config.RED_WINDOW_MONTHS} meses |
| 🟡 Amarillo | **Que no se escape nadie**: abrir la conversación y revisar pronto | riesgo ≥ **{100 * thr_yellow:.1f} %** o ventana ≤ {config.YELLOW_WINDOW_MONTHS} meses |
| 🟢 Verde | Seguimiento habitual | lo demás |

El umbral amarillo es el más alto con el que rojo + amarillo detecta al menos al **{100 * args.target:.0f} %**
de quienes necesitarán sonda en 6 meses. **Se eligió con los pacientes de entrenamiento** y se mide
una sola vez en prueba (partición por paciente). Sensibilidad y valores predictivos con censura
(Aalen-Johansen). Visitas = visitas sin sonda todavía.

## Resultado en prueba

{fmt_table(after)}

- **«detecta»**: de quienes necesitaron sonda en los 6 meses siguientes, a cuántos había avisado ese color.
- **«aciertan los rojos»**: de las visitas en rojo, cuántas necesitaron sonda en 6 meses.
- **«verde sin sonda a 6 m»**: de las visitas en verde, cuántas no la necesitaron (tranquilidad del verde).

**En una frase:** el rojo detecta al {pct(g['Todos']['sens_rojo'])} y el nivel de alerta completo (rojo + amarillo) al
**{pct(g['Todos']['sens_rojo_amarillo'])}** (inicio espinal {pct(g['Inicio espinal']['sens_rojo_amarillo'])}, bulbar
{pct(g['Inicio bulbar']['sens_rojo_amarillo'])}); en verde quedan el {g['Todos']['%_verde']:.0f} % de las visitas, y
el {pct(g['Todos']['vpn_verde'])} de ellas no necesitó sonda en 6 meses.

## Antes: el nivel de alerta anterior

Amarillo = riesgo ≥ {100 * thr_red / 2:.0f} % (la mitad del rojo), o riesgo a 12 m ≥ {100 * thr_red:.0f} %, o ventana ≤ 6 meses,
o «la respiración llegará antes» con ventana ≤ 12 meses. Esta última regla, por sí sola, ponía en amarillo
cerca del 41 % de las visitas: en PRO-ACT la respiración llega antes en la mayoría. Ahora «¿cuál llega
antes?» se explica en la ficha y no cambia el color.

{fmt_table(before)}

## En entrenamiento (donde se eligió)

{fmt_table(train_ev)}

## Si cambia la relación de daños (solo el rojo; prueba)

{pd.DataFrame(sweep).to_markdown(index=False)}

## Curva de decisión

Usar el modelo aporta más que «plantearla a todos» o «a nadie» con umbrales entre
**{100 * rng[0]:.0f} %** y **{100 * rng[1]:.0f} %** (riesgo de sonda a 6 meses, prueba). Los dos umbrales del
nivel de alerta ({100 * thr_yellow:.1f} % y {100 * thr_red:.0f} %) {'caen dentro' if rng[0] <= thr_yellow and thr_red <= rng[1] else 'no caen los dos dentro'} de ese rango.

{dc.round(4).to_markdown(index=False)}
"""
    out = ROOT / "reports" / f"semaforo_{'proact' if args.data == 'raw' else args.data}.md"   # solo cifras agregadas
    out.write_text(md)
    print(f"✔ Umbral amarillo guardado en {version} y {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
