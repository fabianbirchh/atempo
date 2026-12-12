"""
#25 · Registrar la decisión sobre la gastrostomía y RESPETARLA (docs/13_producto_explicabilidad.md, D7).

Atempo recomienda; decide el equipo con la persona. Si la persona no quiere la gastrostomía o prefiere
esperar, la app deja de insistir: solo vuelve a avisar si la situación EMPEORA desde ese día (la
recomendación pasa a un nivel más alto) o si se cumple el plazo que se dio.
"""
from __future__ import annotations

from datetime import date

STATUS = {   # clave → (lo que se pulsa en la ficha, cómo se lee en la lista)
    "planteada": ("Se ha planteado", "Planteada"),
    "aceptada": ("Acepta la gastrostomía", "Acepta · pendiente"),
    "pospuesta": ("Prefiere esperar", "Prefiere esperar"),
    "rechazada": ("No la quiere", "No la quiere"),
    "realizada": ("Gastrostomía colocada", "Colocada"),
}
RANK = {"verde": 0, "amarillo": 1, "rojo": 2}


def _day(x) -> date | None:
    if x is None or x != x or x == "":
        return None
    return x if isinstance(x, date) else date.fromisoformat(str(x)[:10])


def _clean(dec: dict | None) -> dict | None:
    """Lo que llega de la base de datos puede traer NaN donde no hay valor: se trata como vacío."""
    if not dec:
        return None
    return {k: (None if isinstance(v, float) and v != v else v) for k, v in dec.items()}


def respected(dec: dict | None, light: str | None, today: date | None = None) -> tuple[bool, str | None]:
    """¿Se respeta la decisión (no se insiste)? Y, si vuelve a avisar, por qué."""
    dec = _clean(dec)
    if not dec or not dec.get("status"):
        return False, None
    st = dec["status"]
    if st in ("aceptada", "realizada"):
        return True, None
    if st == "planteada":
        return False, None                       # en conversación: la recomendación sigue a la vista
    worse = RANK.get(light, -1) > RANK.get(dec.get("light"), -1) if dec.get("light") else False
    if worse:
        return False, "la situación ha empeorado desde que se decidió"
    if st == "pospuesta":
        until = _day(dec.get("until_date"))
        if until and until <= (today or date.today()):
            return False, "se ha cumplido el plazo que se dio"
    return True, None


def group(light: str | None, dec: dict | None, today: date | None = None) -> str:
    """Sección de la lista de pacientes: hablar · vigilar · decidido · estable · sonda · sin datos."""
    dec = _clean(dec)
    st = (dec or {}).get("status")
    if light == "gris" or st == "realizada":
        return "sonda"
    ok, _ = respected(dec, light, today)
    if ok:
        return "decidido"
    return {"rojo": "hablar", "amarillo": "vigilar", "verde": "estable"}.get(light, "sin")


def describe(dec: dict | None, light: str | None = None, today: date | None = None) -> str | None:
    """Frase corta para la lista y la ficha: «No la quiere · 4 dic», «Prefiere esperar hasta marzo»…"""
    dec = _clean(dec)
    if not dec or not dec.get("status"):
        return None
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    f = lambda d: f"{d.day} {meses[d.month - 1]}"  # noqa: E731
    d = _day(dec.get("decision_date"))
    txt = STATUS[dec["status"]][1]
    if dec["status"] == "pospuesta" and _day(dec.get("until_date")):
        txt += f" hasta el {f(_day(dec['until_date']))}"
    elif d:
        txt += f" · {f(d)}"
    return txt
