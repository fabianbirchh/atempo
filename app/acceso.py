"""
Entrada a Atempo: pantalla de carga, «¿Quién eres?» e inicio de sesión.

DEMO: las credenciales son de prueba y están aquí en claro (no hay usuarios reales
ni datos reales). En producción esto iría contra el sistema de identidad del hospital.

    Equipo clínico  ->  usuario «doctor»    contraseña «123»
    Paciente        ->  usuario «paciente»  contraseña «123»

Se acepta también un correo cuyo nombre sea el usuario (p. ej. doctor@hospital.cat).
La sesión se recuerda en la URL (?s=clinico | ?s=paciente) para que los enlaces del
calendario, que recargan la página, no te devuelvan al inicio.
"""
from __future__ import annotations

import html

import streamlit as st

from ui import MARK

DEMO_USERS = {
    "doctor": {"password": "123", "role": "clinico", "name": "Equipo de la unidad de ELA"},
    "paciente": {"password": "123", "role": "paciente", "name": "Paciente"},
}
ROLES = {
    "clinico": {"title": "Equipo clínico", "sub": "Neurología, enfermería gestora de casos, nutrición y neumología.",
                "cta": "Soy del equipo clínico", "user": "doctor", "glyph": "+"},
    "paciente": {"title": "Paciente o familia", "sub": "Información clara sobre tu situación y qué preguntar en la consulta.",
                 "cta": "Soy paciente o familiar", "user": "paciente", "glyph": "♡"},
}

GATE_CSS = """
<style>
section[data-testid="stSidebar"], [data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"], header[data-testid="stHeader"] {display:none !important;}
.block-container {max-width: 860px !important; padding-top: 9vh !important;}
.gate-logo {width:64px;height:64px;margin:0 auto 18px;}
.gate-logo svg {width:64px;height:64px;}
.gate-h {text-align:center;font:700 2.35rem/1.15 Inter,sans-serif;letter-spacing:-.03em;color:#0F172A;margin:0;}
.gate-p {text-align:center;color:#64748B;font-size:1.05rem;margin:10px 0 34px;}
.gate-card {padding:26px 24px 14px;}
.gate-glyph {width:44px;height:44px;border-radius:12px;background:#FBEFEE;color:#A6322D;
  font:600 22px/44px Inter,sans-serif;text-align:center;margin-bottom:16px;}
.gate-ct {font:650 1.2rem/1.3 Inter,sans-serif;color:#0F172A;letter-spacing:-.01em;}
.gate-cs {color:#64748B;font-size:.95rem;line-height:1.5;margin:6px 0 18px;min-height:2.9em;}
.gate-hint {margin-top:12px;text-align:center;color:#94A3B8;font-size:.8rem;}
.gate-hint b {color:#64748B;font-weight:600;}
[data-testid="InputInstructions"] {display:none !important;}
.gate-err {margin-top:10px;padding:10px 14px;border-radius:12px;background:#FBEFEE;color:#7E2420;font-size:.92rem;}
.gate-foot {text-align:center;color:#94A3B8;font-size:.8rem;margin-top:40px;}
.st-key-gate_role_clinico, .st-key-gate_role_paciente {
  background:#fff;border:1px solid #E2E8F0;border-radius:20px;transition:all .25s cubic-bezier(.2,.8,.2,1);}
.st-key-gate_role_clinico:hover, .st-key-gate_role_paciente:hover {
  border-color:#EFCFCC;box-shadow:0 18px 40px -22px rgba(166,50,45,.45);transform:translateY(-2px);}
.st-key-gate_role_clinico, .st-key-gate_role_paciente {padding:0 24px 24px;}
.st-key-gate_login {background:#fff;border:1px solid #E2E8F0;border-radius:20px;padding:28px 28px 22px;
  max-width:440px;margin:0 auto;}
.st-key-gate_back button, .st-key-logout button {border:none !important;background:transparent !important;
  box-shadow:none !important;color:#64748B !important;padding-left:0 !important;min-height:0 !important;}
.st-key-gate_back button:hover, .st-key-logout button:hover {color:#A6322D !important;}
.gate-in {animation: gateIn .55s cubic-bezier(.2,.8,.2,1) both;}
@keyframes gateIn {from {opacity:0; transform:translateY(10px);} to {opacity:1; transform:none;}}
</style>
"""

SPLASH = """
<style>
#pg-splash {position:fixed;inset:0;z-index:999999;background:#F6F7F9;display:flex;flex-direction:column;
  align-items:center;justify-content:center;animation:splashOut .7s cubic-bezier(.4,0,.2,1) 2.1s forwards;}
#pg-splash .s-logo {width:96px;height:96px;animation:logoIn .9s cubic-bezier(.2,.8,.2,1) both;}
#pg-splash .s-logo svg {width:96px;height:96px;animation:spinIn 1.6s cubic-bezier(.2,.8,.2,1) both;}
#pg-splash .s-logo svg path {stroke-dasharray:60;stroke-dashoffset:60;animation:draw 1s cubic-bezier(.65,0,.35,1) .2s forwards;}
#pg-splash .s-logo svg circle {transform-box:fill-box;transform-origin:center;opacity:0;
  animation:pop .5s cubic-bezier(.2,1.6,.4,1) 1.05s forwards;}
@keyframes draw {to {stroke-dashoffset:0;}}
@keyframes pop {from {opacity:0;transform:scale(.2);} to {opacity:1;transform:scale(1);}}
@keyframes spinIn {from {transform:rotate(-40deg);} to {transform:none;}}
#pg-splash .s-name {margin-top:22px;font:700 1.9rem 'Plus Jakarta Sans',Inter,sans-serif;letter-spacing:-.03em;color:#0F172A;
  animation:fadeUp .7s cubic-bezier(.2,.8,.2,1) .25s both;}
#pg-splash .s-sub {margin-top:6px;color:#64748B;font-size:.95rem;animation:fadeUp .7s cubic-bezier(.2,.8,.2,1) .4s both;}
#pg-splash .s-bar {margin-top:34px;width:160px;height:3px;border-radius:3px;background:#E2E8F0;overflow:hidden;
  animation:fadeUp .6s ease .5s both;}
#pg-splash .s-bar i {display:block;height:100%;width:0;border-radius:3px;
  background:linear-gradient(90deg,#A6322D,#2F5D8A);animation:load 1.3s cubic-bezier(.65,0,.35,1) .6s forwards;}
@keyframes logoIn {from {opacity:0;transform:scale(.6) rotate(-8deg);} to {opacity:1;transform:none;}}
@keyframes breathe {0%,100% {transform:scale(1);} 50% {transform:scale(1.04);}}
@keyframes fadeUp {from {opacity:0;transform:translateY(8px);} to {opacity:1;transform:none;}}
@keyframes load {to {width:100%;}}
@keyframes splashOut {to {opacity:0;visibility:hidden;transform:scale(1.02);}}
</style>
<div id="pg-splash"><div class="s-logo">__MARK__</div><div class="s-name">atempo</div>
<div class="s-sub">Comer y respirar, a tiempo</div><div class="s-bar"><i></i></div></div>
""".replace("__MARK__", MARK)


def check(username: str, password: str, role: str) -> dict | None:
    """Devuelve el usuario si las credenciales de demo son correctas para ese rol."""
    u = (username or "").strip().lower().split("@")[0]
    user = DEMO_USERS.get(u)
    if user and password == user["password"] and user["role"] == role:
        return {"user": u, "role": role, "name": user["name"]}
    return None


def restore_from_url() -> None:
    """Si la URL trae ?s=clinico|paciente (p. ej. tras un enlace del calendario), mantiene la sesión."""
    s = st.query_params.get("s")
    if "auth" not in st.session_state and s in ROLES:
        u = ROLES[s]["user"]
        st.session_state["auth"] = {"user": u, "role": s, "name": DEMO_USERS[u]["name"]}


def logout() -> None:
    for k in ("auth", "gate_role", "gate_err", "page", "nav", "came_from", "nv_mode", "nv_pid", "nv_direct"):
        st.session_state.pop(k, None)
    if "s" in st.query_params:
        del st.query_params["s"]
    st.session_state["splash_seen"] = True


def _role_screen() -> None:
    st.markdown(f'<div class="gate-in"><div class="gate-logo">{MARK}</div>'
                '<h1 class="gate-h">¿Quién eres?</h1>'
                '<p class="gate-p">Elige cómo quieres entrar en Atempo.</p></div>', unsafe_allow_html=True)
    cols = st.columns(2, gap="medium")
    for col, role in zip(cols, ROLES):
        r = ROLES[role]
        with col, st.container(key=f"gate_role_{role}"):
            st.markdown(f'<div class="gate-card gate-in" style="padding:26px 0 0">'
                        f'<div class="gate-glyph">{r["glyph"]}</div>'
                        f'<div class="gate-ct">{r["title"]}</div><div class="gate-cs">{r["sub"]}</div></div>',
                        unsafe_allow_html=True)
            if st.button(r["cta"], key=f"gate_pick_{role}", type="primary" if role == "clinico" else "secondary",
                         width="stretch"):
                st.session_state["gate_role"] = role
                st.session_state.pop("gate_err", None)
                st.rerun()


def _login_screen(role: str) -> None:
    r = ROLES[role]
    st.markdown(f'<div class="gate-in"><div class="gate-logo">{MARK}</div>'
                f'<h1 class="gate-h">Inicia sesión</h1>'
                f'<p class="gate-p">{r["title"]}</p></div>', unsafe_allow_html=True)
    with st.container(key="gate_login"):
        with st.form("gate_form", border=False):
            user = st.text_input("Correo o usuario", key="gate_user", placeholder=f"{r['user']}@hospital.cat")
            pwd = st.text_input("Contraseña", type="password", key="gate_pwd")
            sent = st.form_submit_button("Entrar", type="primary", width="stretch")
        if sent:
            auth = check(user, pwd, role)
            if auth:
                st.session_state["auth"] = auth
                st.session_state["page"] = "Pacientes"      # al entrar, siempre la lista de pacientes
                st.session_state.pop("gate_err", None)
                st.query_params["s"] = role
                st.rerun()
            st.session_state["gate_err"] = True
        if st.session_state.get("gate_err"):
            st.markdown('<div class="gate-err">Usuario o contraseña incorrectos.</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="gate-hint">Demo · <b>{r["user"]}</b> / <b>123</b></div>', unsafe_allow_html=True)
        if st.button("← Cambiar de perfil", key="gate_back", type="tertiary"):
            st.session_state.pop("gate_role", None)
            st.session_state.pop("gate_err", None)
            st.rerun()


def gate() -> dict:
    """Devuelve el usuario con sesión iniciada. Si no hay sesión, pinta la entrada y para la app."""
    restore_from_url()
    if "auth" in st.session_state:
        return st.session_state["auth"]
    st.markdown(GATE_CSS, unsafe_allow_html=True)
    if not st.session_state.get("splash_seen"):
        st.markdown(SPLASH, unsafe_allow_html=True)
        st.session_state["splash_seen"] = True
    role = st.session_state.get("gate_role")
    if role in ROLES:
        _login_screen(role)
    else:
        _role_screen()
    st.markdown('<div class="gate-foot">Prototipo de investigación · bitsxlaMarató 2026 · datos sintéticos</div>',
                unsafe_allow_html=True)
    st.stop()


css_logout = (".st-key-logout button {border:none !important;background:transparent !important;"
              "box-shadow:none !important;color:#64748B !important;padding-left:0 !important;}"
              ".st-key-logout button:hover {color:#A6322D !important;}")


def user_menu(auth: dict) -> None:
    """Contenido del menú de usuario (barra superior): quién eres y cerrar sesión."""
    st.markdown(f"**{html.escape(auth['name'])}**  \n{ROLES[auth['role']]['title']} · sesión de demostración")
    if st.button("Cerrar sesión", key="logout", width="stretch"):
        logout()
        st.rerun()


def sidebar_user(auth: dict) -> None:
    """Usuario y botón de cerrar sesión, al pie de la barra lateral."""
    st.sidebar.markdown(
        "<style>" + css_logout + "</style>"
        f"<div class='pg-note' style='margin-top:18px'><b style='color:#0F172A'>{html.escape(auth['name'])}</b><br>"
        f"{ROLES[auth['role']]['title']}</div>", unsafe_allow_html=True)
    if st.sidebar.button("Cerrar sesión", key="logout", type="tertiary"):
        logout()
        st.rerun()
