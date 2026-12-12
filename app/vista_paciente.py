"""
Interfaz del PACIENTE (y su familia) · PEGasus

Se enseña en la consulta o se entrega impresa (decisión D1 de docs/13): no es una
app que la persona consulte sola. Principios: sin cifras por defecto (D3), nada de
supervivencia (D11), lenguaje claro, castellano y catalán.

Enganches para Guillem (app/ui_clinico.py). Si existen, se usan; si no, se usa lo de aquí:
    ui_clinico.render_hoja_casa(patient: dict, res: dict, lang: str) -> None   # #29 hoja para casa
    ui_clinico.textos_paciente(lang: str) -> dict                               # textos revisados (opcional)
        claves: "que_es", "preguntas" (lista), "senales" (lista)

La interfaz del equipo clínico está en app.py. Esta solo LEE la salida del modelo
(predict.predict_from_frames) y los textos de explain/narrator: no calcula nada clínico.
"""
from __future__ import annotations

import streamlit as st

import ui

TXT = {
    "es": {
        "kicker": "Para la persona y su familia",
        "when": "¿Cuándo conviene hablarlo?",
        "what_title": "¿Qué es la gastrostomía?",
        "que_es": ("Es un tubo fino que se coloca en el estómago, a través de la piel, con una intervención corta. "
                   "Sirve para recibir alimento, agua y medicación cuando tragar cuesta o cansa. Se puede seguir "
                   "comiendo por la boca lo que apetezca y sea seguro. Es más segura cuando todavía se respira bien, "
                   "y por eso se habla de ella con tiempo."),
        "q_title": "Preguntas para tu próxima visita",
        "s_title": "Qué observar en casa",
        "senales": ["Si tragar cuesta más, si toses al comer o beber, o si las comidas se alargan.",
                    "Si pierdes peso: pesarte una vez por semana ayuda a verlo.",
                    "Si te falta el aire al tumbarte o te despiertas cansado o cansada.",
                    "Ante cualquiera de estas señales, coméntalo con tu equipo sin esperar a la cita."],
        "numbers": "Quiero ver números",
        "numbers_help": "Algunas personas prefieren saber cifras y otras no. Las dos opciones están bien.",
        "picto": "De cada 100 personas en una situación parecida, unas {n} necesitan ayuda para alimentarse "
                 "(como la gastrostomía) en el próximo año.",
        "picto_note": "Es una estimación orientativa, no una certeza sobre ti. Tu equipo te ayuda a interpretarla.",
        "family": "Para la familia",
        "sheet": "Descargar hoja para casa",
        "decide": "La decisión la tomáis tú y tu equipo médico, con calma y según lo que es importante para ti.",
    },
    "ca": {
        "kicker": "Per a la persona i la seva família",
        "when": "Quan convé parlar-ne?",
        "what_title": "Què és la gastrostomia?",
        "que_es": ("És un tub prim que es col·loca a l'estómac, a través de la pell, amb una intervenció curta. "
                   "Serveix per rebre aliment, aigua i medicació quan empassar costa o cansa. Es pot continuar "
                   "menjant per la boca el que vingui de gust i sigui segur. És més segura quan encara es respira bé, "
                   "i per això se'n parla amb temps."),
        "q_title": "Preguntes per a la propera visita",
        "s_title": "Què observar a casa",
        "senales": ["Si empassar costa més, si tusses en menjar o beure, o si els àpats s'allarguen.",
                    "Si perds pes: pesar-te un cop per setmana ajuda a veure-ho.",
                    "Si et falta l'aire en estirar-te o et despertes cansat o cansada.",
                    "Davant de qualsevol d'aquests senyals, comenta-ho amb el teu equip sense esperar la cita."],
        "numbers": "Vull veure xifres",
        "numbers_help": "Algunes persones prefereixen saber xifres i d'altres no. Les dues opcions estan bé.",
        "picto": "De cada 100 persones en una situació semblant, unes {n} necessiten ajuda per alimentar-se "
                 "(com la gastrostomia) durant el proper any.",
        "picto_note": "És una estimació orientativa, no una certesa sobre tu. El teu equip t'ajuda a interpretar-la.",
        "family": "Per a la família",
        "sheet": "Descarregar full per a casa",
        "decide": "La decisió la preneu tu i el teu equip mèdic, amb calma i segons el que és important per a tu.",
    },
}


def _hook(name):
    try:
        import ui_clinico  # de Guillem
        return getattr(ui_clinico, name, None)
    except ImportError:
        return None


def pictograma(n: int) -> str:
    """100 personas en una cuadrícula de 10×10; `n` resaltadas (D3)."""
    n = max(0, min(100, int(round(n))))
    dots = "".join(
        f'<span style="width:14px;height:14px;border-radius:50%;display:inline-block;'
        f'background:{"#4F46E5" if i < n else "#E2E8F0"}"></span>' for i in range(100))
    return f'<div style="display:grid;grid-template-columns:repeat(10,14px);gap:6px;margin:6px 0 12px">{dots}</div>'


def hoja_casa(alias: str, title: str, text: str, t: dict) -> str:
    preguntas = "\n".join(f"- {q}" for q in t["preguntas"])
    senales = "\n".join(f"- {s}" for s in t["senales"])
    return (f"# PEGasus · {alias}\n\n## {title}\n\n{text}\n\n## {t['what_title']}\n\n{t['que_es']}\n\n"
            f"## {t['q_title']}\n\n{preguntas}\n\n## {t['s_title']}\n\n{senales}\n\n{t['decide']}\n")


def render(*, pt: dict, res: dict, lang: str, narrate) -> None:
    """Pinta la vista del paciente. `narrate(audience, lang) -> texto` la da app.py (narrador con caché)."""
    t = dict(TXT[lang])
    t["preguntas"] = list(ui.PATIENT_QUESTIONS[lang])
    extra = _hook("textos_paciente")
    if extra:
        try:
            t.update({k: v for k, v in extra(lang).items() if v})
        except Exception:  # noqa: BLE001 — si falla lo de Guillem, seguimos con lo nuestro
            pass

    pr = res["prediction"]
    light = pr["traffic_light"]
    title = ui.PATIENT_TITLE[lang][light]
    text = narrate("paciente", lang)
    body = "<br><br>".join(ui.esc(x) for x in text.split("\n\n") if x.strip())
    ui.patient_card(light, title, body)
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

    c1, c2 = st.columns([1.2, 1], gap="medium")
    with c1:
        if light != "gris":
            with st.container(border=True):
                st.markdown(f"### {t['when']}")
                ui.patient_steps(light, lang)
            st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(f"### {t['what_title']}")
            st.markdown(f"<div style='font-size:1.02rem;line-height:1.65;color:#334155'>{ui.esc(t['que_es'])}</div>",
                        unsafe_allow_html=True)
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(f"### {t['q_title']}")
            st.markdown("".join(f'<div class="pg-factor"><span>{ui.esc(q)}</span></div>' for q in t["preguntas"]),
                        unsafe_allow_html=True)
    with c2:
        with st.container(border=True):
            st.markdown(f"### {t['s_title']}")
            st.markdown("".join(f'<div class="pg-factor"><span>{ui.esc(s)}</span></div>' for s in t["senales"]),
                        unsafe_allow_html=True)
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        with st.container(border=True):
            show = st.toggle(t["numbers"], key="pm_numbers", help=t["numbers_help"])
            if show and light != "gris":
                n = round(100 * (pr.get("p_n_12m") or 0))
                st.markdown(pictograma(n), unsafe_allow_html=True)
                st.markdown(f"<div style='color:#334155;font-size:.95rem'>{ui.esc(t['picto'].format(n=n))}</div>"
                            f"<div class='pg-note' style='margin-top:6px'>{ui.esc(t['picto_note'])}</div>",
                            unsafe_allow_html=True)
            elif not show:
                st.markdown(f"<div class='pg-note'>{ui.esc(t['numbers_help'])}</div>", unsafe_allow_html=True)
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        with st.expander(t["family"]):
            st.markdown(narrate("familia", lang))

    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    hook = _hook("render_hoja_casa")
    if hook:
        hook(pt, res, lang)
    else:
        st.download_button(t["sheet"], data=hoja_casa(pt["alias"], title, text, t),
                           file_name=f"pegasus_{pt['alias']}_hoja_casa_{lang}.md", type="primary")
    st.markdown(f"<div class='pg-note' style='margin-top:10px'>{ui.esc(t['decide'])}</div>", unsafe_allow_html=True)
