"""
Interfaz del PACIENTE (y su familia) · Atempo

Se enseña en la consulta o se entrega impresa (decisión D1 de docs/13): no es una
app que la persona consulte sola. Principios: sin cifras por defecto (D3), nada de
supervivencia (D11), lenguaje claro, castellano y catalán, y accesible para la ELA
(letra grande, botones grandes, nada que escribir).

Estructura en bloques (pestañas), para no tener una página larga:
    Tu situación · La gastrostomía · Preparar la visita · Para la familia

Enganches para Guillem (app/ui_clinico.py). Si existen, se usan; si no, se usa lo de aquí:
    ui_clinico.render_hoja_casa(patient: dict, res: dict, lang: str) -> None   # #29 hoja para casa
    ui_clinico.textos_paciente(lang: str) -> dict                               # textos revisados (opcional)
        claves: "que_es", "preguntas" (lista), "senales" (lista)

La interfaz del equipo clínico está en app.py. Esta solo LEE la salida del modelo
(predict.predict_from_frames) y los textos de explain/narrator: no calcula nada clínico.
"""
from __future__ import annotations

from datetime import date, datetime

import streamlit as st
import streamlit.components.v1 as components

import ui

TXT = {
    "es": {
        "lang": "es",
        "kicker": "Para ti y tu familia",
        "hello": "Tu resumen de hoy",
        "sub": "Código {alias} · última visita el {fecha}",
        "tabs": ["Tu situación", "La gastrostomía", "Preparar la visita", "Para la familia"],
        "when": "¿Cuándo conviene hablarlo?",
        "here": "Estás aquí",
        "next_title": "Tu próxima cita",
        "next_none": "Todavía no hay una cita nueva. Tu equipo te llamará para darte fecha.",
        "next_when": "{dia} a las {hora}",
        "next_left": "Faltan {n} días",
        "next_today": "Es hoy",
        "next_tomorrow": "Es mañana",
        "what_title": "¿Qué es la gastrostomía?",
        "que_es": ("Es un tubo fino que se coloca en el estómago, a través de la piel, con una intervención corta. "
                   "Sirve para recibir alimento, agua y medicación cuando tragar cuesta o cansa. Se puede seguir "
                   "comiendo por la boca lo que apetezca y sea seguro. Es más segura cuando todavía se respira bien, "
                   "y por eso se habla de ella con tiempo."),
        "keys": [("Para qué sirve", "Recibir alimento, agua y medicación cuando tragar cuesta o cansa."),
                 ("Por qué con tiempo", "La intervención es más segura cuando todavía se respira bien."),
                 ("Qué no cambia", "Puedes seguir comiendo por la boca lo que te apetezca y sea seguro.")],
        "q_title": "Preguntas para tu próxima visita",
        "q_help": "Marca las que quieras hacer: saldrán en la hoja para casa.",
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
        "sheet_title": "Hoja para casa",
        "sheet_help": "Todo lo de esta pantalla en una hoja para imprimir o guardar.",
        "sheet": "Descargar hoja para casa",
        "print": "Imprimir",
        "decide": "La decisión la tomáis tú y tu equipo médico, con calma y según lo que es importante para ti.",
        "logout": "Salir",
        "mood_title": "¿Cómo te sientes estos días?",
        "mood_help": "Pulsa las que encajen. Saldrán en la hoja para casa.",
        "moods": ["Bien", "Cansado o cansada", "Preocupado o preocupada", "Triste", "Con dolor", "Con ganas de hablarlo"],
        "notes_title": "Tus preguntas o lo que quieras contar",
        "notes_help": "Es opcional. Puede escribirlo alguien de tu familia, o puedes dictarlo con la voz "
                      "(en Windows, tecla Windows + H; en el móvil, el micrófono del teclado).",
        "notes_ph": "Por ejemplo: ¿puedo seguir yendo a la piscina?",
        "notes_private": "No se guarda en ningún sitio: solo está en esta pantalla y en la hoja que descargues.",
        "sheet_mood": "Cómo me siento",
        "sheet_notes": "Mis preguntas y notas",
        "visits_title": "Tus próximas visitas",
        "cal_days": ["L", "M", "X", "J", "V", "S", "D"],
        "wd_short": ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"],
        "visit": {"Revisión": "Revisión con neurología: cómo estás y próximos pasos",
                  "Primera visita": "Primera visita con tu unidad de ELA",
                  "Hablar de la gastrostomía": "Hablar de la gastrostomía con tu equipo",
                  "Control respiratorio": "Control de la respiración",
                  "Nutrición": "Nutrición: tu peso y cómo comes",
                  "Neumología": "Neumología: prueba de respiración",
                  "Enfermería": "Enfermería: cuidado de la sonda"},
        "visit_peg": " Hablaréis de la gastrostomía.",
        "state": {"verde": "Seguimiento habitual", "amarillo": "Para ir hablándolo", "rojo": "Para hablarlo ahora",
                  "gris": "Con sonda"},
        "listen": "Escuchar",
        "stop": "Parar",
        "contact_title": "Si necesitas ayuda",
        "contact_unit": "Tu unidad de ELA",
        "contact_call": "Llama a tu unidad si notas alguno de los cambios de «Qué observar en casa».",
        "urgent_title": "Llama al 112 si…",
        "urgent": ["Te atragantas y no puedes respirar, toser ni hablar.",
                   "Te falta mucho el aire estando en reposo, o empeora de golpe.",
                   "Tienes los labios o los dedos azulados, o estás muy adormilado o confuso.",
                   "Tienes fiebre con tos o flemas después de atragantarte."],
        "proc_title": "Cómo es el proceso, paso a paso",
        "proc": [("Hablarlo", "Lo hablas con tu neuróloga y con tu familia. No hace falta decidir el mismo día."),
                 ("Valoración", "Nutrición y neumología revisan cómo comes y cómo respiras, para elegir el mejor "
                                "momento y la técnica más segura."),
                 ("La intervención", "Es corta. Se hace en el hospital y suele requerir un ingreso breve."),
                 ("Primeros días", "Se empieza poco a poco. Enfermería os enseña a ti y a tu familia a usar y "
                                   "limpiar la sonda."),
                 ("En casa", "Sigues comiendo por la boca lo que sea seguro, y la sonda completa el alimento, "
                             "el agua y la medicación.")],
        "pref_title": "¿Qué es importante para ti?",
        "pref_help": "Marca lo que sientas. Saldrá en la hoja para casa, para hablarlo con tu equipo.",
        "prefs": ["Quiero seguir comiendo por la boca lo que me guste, mientras sea seguro.",
                  "Me preocupa la intervención.",
                  "Me preocupa ser una carga para mi familia.",
                  "Quiero tener información, pero no decidir todavía.",
                  "Quiero que mi familia participe en la decisión."],
        "pref_note": "Esperar, o decidir que no, también son opciones válidas. Puedes cambiar de opinión cuando quieras.",
        "tube_tab": "Tu sonda",
        "tube_title": "Cuidar tu sonda",
        "tube": ["Limpia cada día la piel alrededor de la sonda con agua y jabón, y sécala bien.",
                 "Pasa agua por la sonda antes y después de cada toma y de cada medicación, para que no se tape.",
                 "Mantente incorporado o incorporada al recibir alimento y un rato después.",
                 "Avisa a tu unidad si la piel está roja, duele o supura, o si la sonda se tapa.",
                 "Si la sonda se sale, tapa el orificio con una gasa limpia y llama ese mismo día: "
                 "se puede cerrar en pocas horas."],
        "tube_now": "Lo más importante ahora",
        "tube_now_txt": ["Cuidar la piel y la sonda cada día.",
                         "Seguir vigilando la respiración: tu equipo lo revisa en cada visita.",
                         "Comer por la boca solo lo que sea seguro y apetezca."],
        "q_tube": ["¿Cada cuánto hay que revisar o cambiar la sonda?",
                   "¿Qué hago si la sonda se tapa o se sale?",
                   "¿Puedo seguir comiendo algo por la boca?",
                   "¿Cómo vamos a vigilar la respiración a partir de ahora?"],
        "res_title": "Apoyo y recursos",
        "res": [("Fundació Catalana d'ELA Miquel Valls", "Atención y acompañamiento a personas con ELA y sus "
                 "familias en Cataluña.", "https://fundaciomiquelvalls.org/"),
                ("adELA · Asociación Española de ELA", "Asesoramiento y apoyo a personas con ELA y familiares "
                 "en toda España.", "https://adelaweb.org/"),
                ("Canal Salut · ELA", "Información de la Generalitat sobre la ELA, decisiones compartidas y "
                 "voluntades anticipadas.", "https://canalsalut.gencat.cat/ca/salut-a-z/e/esclerosi-lateral-amiotrofica/")],
        "months": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                   "octubre", "noviembre", "diciembre"],
        "days": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
    },
    "ca": {
        "lang": "ca",
        "kicker": "Per a tu i la teva família",
        "hello": "El teu resum d'avui",
        "sub": "Codi {alias} · última visita el {fecha}",
        "tabs": ["La teva situació", "La gastrostomia", "Preparar la visita", "Per a la família"],
        "when": "Quan convé parlar-ne?",
        "here": "Ets aquí",
        "next_title": "La teva propera cita",
        "next_none": "Encara no hi ha cap cita nova. El teu equip et trucarà per donar-te dia.",
        "next_when": "{dia} a les {hora}",
        "next_left": "Falten {n} dies",
        "next_today": "És avui",
        "next_tomorrow": "És demà",
        "what_title": "Què és la gastrostomia?",
        "que_es": ("És un tub prim que es col·loca a l'estómac, a través de la pell, amb una intervenció curta. "
                   "Serveix per rebre aliment, aigua i medicació quan empassar costa o cansa. Es pot continuar "
                   "menjant per la boca el que vingui de gust i sigui segur. És més segura quan encara es respira bé, "
                   "i per això se'n parla amb temps."),
        "keys": [("Per a què serveix", "Rebre aliment, aigua i medicació quan empassar costa o cansa."),
                 ("Per què amb temps", "La intervenció és més segura quan encara es respira bé."),
                 ("Què no canvia", "Pots continuar menjant per la boca el que et vingui de gust i sigui segur.")],
        "q_title": "Preguntes per a la propera visita",
        "q_help": "Marca les que vulguis fer: sortiran al full per a casa.",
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
        "sheet_title": "Full per a casa",
        "sheet_help": "Tot el d'aquesta pantalla en un full per imprimir o desar.",
        "sheet": "Descarregar full per a casa",
        "print": "Imprimir",
        "decide": "La decisió la preneu tu i el teu equip mèdic, amb calma i segons el que és important per a tu.",
        "logout": "Sortir",
        "mood_title": "Com et sents aquests dies?",
        "mood_help": "Prem les que encaixin. Sortiran al full per a casa.",
        "moods": ["Bé", "Cansat o cansada", "Preocupat o preocupada", "Trist o trista", "Amb dolor", "Amb ganes de parlar-ne"],
        "notes_title": "Les teves preguntes o el que vulguis explicar",
        "notes_help": "És opcional. Ho pot escriure algú de la teva família, o ho pots dictar amb la veu "
                      "(a Windows, tecla Windows + H; al mòbil, el micròfon del teclat).",
        "notes_ph": "Per exemple: puc continuar anant a la piscina?",
        "notes_private": "No es desa enlloc: només és en aquesta pantalla i al full que descarreguis.",
        "sheet_mood": "Com em sento",
        "sheet_notes": "Les meves preguntes i notes",
        "visits_title": "Les teves properes visites",
        "cal_days": ["Dl", "Dt", "Dc", "Dj", "Dv", "Ds", "Dg"],
        "wd_short": ["dl.", "dt.", "dc.", "dj.", "dv.", "ds.", "dg."],
        "visit": {"Revisión": "Revisió amb neurologia: com estàs i propers passos",
                  "Primera visita": "Primera visita amb la teva unitat d'ELA",
                  "Hablar de la gastrostomía": "Parlar de la gastrostomia amb el teu equip",
                  "Control respiratorio": "Control de la respiració",
                  "Nutrición": "Nutrició: el teu pes i com menges",
                  "Neumología": "Pneumologia: prova de respiració",
                  "Enfermería": "Infermeria: cura de la sonda"},
        "visit_peg": " Parlareu de la gastrostomia.",
        "state": {"verde": "Seguiment habitual", "amarillo": "Per anar-ne parlant", "rojo": "Per parlar-ne ara",
                  "gris": "Amb sonda"},
        "listen": "Escoltar",
        "stop": "Aturar",
        "contact_title": "Si necessites ajuda",
        "contact_unit": "La teva unitat d'ELA",
        "contact_call": "Truca a la teva unitat si notes algun dels canvis de «Què observar a casa».",
        "urgent_title": "Truca al 112 si…",
        "urgent": ["T'ennueges i no pots respirar, tossir ni parlar.",
                   "Et falta molt l'aire estant en repòs, o empitjora de cop.",
                   "Tens els llavis o els dits blavosos, o estàs molt endormiscat o confós.",
                   "Tens febre amb tos o mocs després d'ennuegar-te."],
        "proc_title": "Com és el procés, pas a pas",
        "proc": [("Parlar-ne", "Ho parles amb la teva neuròloga i amb la teva família. No cal decidir el mateix dia."),
                 ("Valoració", "Nutrició i pneumologia revisen com menges i com respires, per triar el millor "
                               "moment i la tècnica més segura."),
                 ("La intervenció", "És curta. Es fa a l'hospital i sol requerir un ingrés breu."),
                 ("Primers dies", "Es comença a poc a poc. Infermeria us ensenya a tu i a la teva família a fer servir "
                                  "i netejar la sonda."),
                 ("A casa", "Continues menjant per la boca el que sigui segur, i la sonda completa l'aliment, "
                            "l'aigua i la medicació.")],
        "pref_title": "Què és important per a tu?",
        "pref_help": "Marca el que sentis. Sortirà al full per a casa, per parlar-ne amb el teu equip.",
        "prefs": ["Vull continuar menjant per la boca el que m'agradi, mentre sigui segur.",
                  "Em preocupa la intervenció.",
                  "Em preocupa ser una càrrega per a la meva família.",
                  "Vull tenir informació, però no decidir encara.",
                  "Vull que la meva família participi en la decisió."],
        "pref_note": "Esperar, o decidir que no, també són opcions vàlides. Pots canviar d'opinió quan vulguis.",
        "tube_tab": "La teva sonda",
        "tube_title": "Cuidar la teva sonda",
        "tube": ["Neteja cada dia la pell al voltant de la sonda amb aigua i sabó, i asseca-la bé.",
                 "Passa aigua per la sonda abans i després de cada presa i de cada medicació, perquè no es tapi.",
                 "Mantén-te incorporat o incorporada mentre reps l'aliment i una estona després.",
                 "Avisa la teva unitat si la pell està vermella, fa mal o supura, o si la sonda es tapa.",
                 "Si la sonda surt, tapa l'orifici amb una gasa neta i truca el mateix dia: "
                 "es pot tancar en poques hores."],
        "tube_now": "El més important ara",
        "tube_now_txt": ["Cuidar la pell i la sonda cada dia.",
                         "Continuar vigilant la respiració: el teu equip ho revisa a cada visita.",
                         "Menjar per la boca només el que sigui segur i vingui de gust."],
        "q_tube": ["Cada quant cal revisar o canviar la sonda?",
                   "Què faig si la sonda es tapa o surt?",
                   "Puc continuar menjant alguna cosa per la boca?",
                   "Com vigilarem la respiració a partir d'ara?"],
        "res_title": "Suport i recursos",
        "res": [("Fundació Catalana d'ELA Miquel Valls", "Atenció i acompanyament a persones amb ELA i les seves "
                 "famílies a Catalunya.", "https://fundaciomiquelvalls.org/"),
                ("adELA · Asociación Española de ELA", "Assessorament i suport a persones amb ELA i familiars "
                 "a tot Espanya.", "https://adelaweb.org/"),
                ("Canal Salut · ELA", "Informació de la Generalitat sobre l'ELA, decisions compartides i "
                 "voluntats anticipades.", "https://canalsalut.gencat.cat/ca/salut-a-z/e/esclerosi-lateral-amiotrofica/")],
        "months": ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost", "setembre",
                   "octubre", "novembre", "desembre"],
        "days": ["dilluns", "dimarts", "dimecres", "dijous", "divendres", "dissabte", "diumenge"],
    },
}

# Contacto de la unidad. DEMO: datos ficticios; en producción vendrían de la configuración del hospital.
CONTACT = {"tel": "93 000 00 00", "hours": {"es": "De lunes a viernes, de 8 a 15 h", "ca": "De dilluns a divendres, de 8 a 15 h"},
           "demo": {"es": "Teléfono de demostración", "ca": "Telèfon de demostració"}}

# Paleta de la vista del paciente: azul de la marca para la interfaz; el rojo, solo para lo urgente (112).
BLUE, BLUE_SOFT, BLUE_LINE = "#2F5D8A", "#EEF4FA", "#C9DAEC"
# Tono suave de la tarjeta principal según el estado: (fondo, borde, acento). Misma paleta que la app del equipo:
# un solo acento (el rojo de Atempo), más intenso cuanta más prioridad; lo estable, en el azul de la marca.
STATE = {"verde": ("#F5F8FB", "#E2E8F0", BLUE), "amarillo": ("#FDF7F6", "#F1DEDC", "#B0554F"),
         "rojo": ("#FBEFEE", "#EDD3D0", "#A6322D"), "gris": ("#F5F8FB", "#E2E8F0", BLUE), None: ("#F5F8FB", "#E2E8F0", BLUE)}

# Accesible para la ELA: letra más grande, más contraste, objetivos grandes. Solo dentro de la vista del paciente.
CSS = """
<style>
.st-key-pm { font-size: 1.08rem; }
.st-key-pm .pg-note { color:#475569 !important; font-size:.98rem !important; line-height:1.6; }
.st-key-pm .pg-factor { font-size:1.05rem !important; padding:14px 16px !important; color:#0F172A; }
.st-key-pm h3 { font-size:1.3rem !important; margin-bottom:.4rem; }
/* Pestañas grandes, fáciles de pulsar (selectores por rol: valen para las versiones nuevas y viejas de Streamlit) */
.st-key-pm [role="tablist"] { gap:10px; border-bottom:none !important; flex-wrap:wrap; }
.st-key-pm [role="tablist"]::after, .st-key-pm [role="tablist"]::before { display:none !important; }
.st-key-pm [data-baseweb="tab-highlight"], .st-key-pm [data-baseweb="tab-border"] { display:none !important; }
.st-key-pm [role="tab"] { padding:12px 22px !important; border-radius:14px; background:#FFFFFF; height:auto !important;
  border:1px solid #E2E8F0 !important; min-height:54px; display:flex; align-items:center; }
.st-key-pm [role="tab"]::after { display:none !important; }
.st-key-pm .react-aria-SelectionIndicator { display:none !important; }   /* la rayita bajo la pestaña activa */
.st-key-pm [role="tab"] p { font-size:1.08rem !important; font-weight:600; color:#334155; margin:0; }
.st-key-pm [role="tab"] { border-color:transparent !important; box-shadow:0 1px 2px rgba(15,23,42,.05); }
.st-key-pm [role="tab"]:hover { border-color:#C9DAEC !important; }
.st-key-pm [role="tab"][aria-selected="true"] { background:#EEF4FA; border-color:#C9DAEC !important; box-shadow:none; }
.st-key-pm [role="tab"][aria-selected="true"] p { color:#2F5D8A !important; }
.st-key-pm [role="tabpanel"], .st-key-pm .stTabPanel { padding-top:20px; }
/* Interruptor y casillas más grandes */
.st-key-pm [data-testid="stCheckbox"] label, .st-key-pm [data-testid="stToggle"] label { min-height:44px; align-items:center; }
.st-key-pm [data-testid="stCheckbox"] p, .st-key-pm [data-testid="stToggle"] p { font-size:1.05rem !important; color:#0F172A; }
.st-key-pm [data-testid="stCheckbox"] label > span:first-child { transform:scale(1.35); margin-right:10px; }
.st-key-pm [data-testid="stToggle"] label > div:first-child { transform:scale(1.3); margin-right:12px; }
.st-key-pm .stButton > button, .st-key-pm .stDownloadButton > button { min-height:52px; font-size:1.05rem; padding:0 22px; }
.pm-key { background:#FFFFFF; border-radius:20px; padding:20px 22px; height:100%;
  box-shadow:0 1px 2px rgba(15,23,42,.04), 0 8px 24px rgba(15,23,42,.05); }
.pm-key b { display:block; font-size:1.08rem; color:#0F172A; margin-bottom:6px; }
.pm-key span { font-size:1.02rem; line-height:1.55; color:#334155; }
.pm-next { display:flex; align-items:center; gap:18px; }
.pm-cal { flex:none; width:72px; border-radius:14px; overflow:hidden; border:1px solid #E2E8F0; text-align:center; background:#fff; }
.pm-cal i { display:block; font-style:normal; background:#2F5D8A; color:#fff; font-size:.8rem; font-weight:700;
  letter-spacing:.06em; text-transform:uppercase; padding:4px 0; }
.pm-cal b { display:block; font:800 1.9rem/1.25 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; padding:4px 0 6px; }
.pm-next-when { font-size:1.15rem; font-weight:700; color:#0F172A; text-transform:none; }
.pm-next-left { color:#475569; font-size:1rem; margin-top:4px; }
.pm-tel { font:800 1.6rem/1.2 'Plus Jakarta Sans',Inter,sans-serif; color:#0F172A; letter-spacing:-.01em; margin:4px 0 2px; }
.pm-tel a { color:inherit; text-decoration:none; }
.pm-urgent { margin-top:14px; border-radius:16px; background:#FBEFEE; border:1px solid #EDD3D0; padding:16px 18px; }
.pm-urgent b { display:block; color:#A6322D; font-size:1.1rem; margin-bottom:6px; }
.pm-urgent ul { margin:0; padding-left:20px; color:#0F172A; font-size:1.02rem; line-height:1.55; }
.pm-urgent li { margin-bottom:4px; }
.pm-proc { position:relative; padding-left:4px; }
.pm-step { display:flex; gap:16px; position:relative; padding-bottom:18px; }
.pm-step:not(:last-child)::before { content:""; position:absolute; left:17px; top:38px; bottom:0; width:2px; background:#E2E8F0; }
.pm-num { flex:none; width:36px; height:36px; border-radius:50%; background:#EEF4FA; color:#2F5D8A;
  font:800 1.05rem/36px 'Plus Jakarta Sans',Inter,sans-serif; text-align:center; }
.pm-step b { display:block; font-size:1.08rem; color:#0F172A; margin-top:6px; }
.pm-step span { display:block; font-size:1.02rem; line-height:1.55; color:#334155; margin-top:2px; }
.pm-res { display:block; padding:14px 16px; border-radius:14px; background:#F8FAFC; border:1px solid #EEF1F5;
  margin-bottom:10px; text-decoration:none !important; }
.pm-res:hover { border-color:#C9DAEC; background:#EEF4FA; }
.pm-res b { display:block; color:#0F172A; font-size:1.05rem; }
.pm-res span { display:block; color:#475569; font-size:.98rem; line-height:1.5; margin-top:2px; }
.pm-pref-note { margin-top:10px; padding:12px 14px; border-radius:12px; background:#F0F7FF; color:#1E3A5F; font-size:1rem; line-height:1.5; }
/* Contenido centrado y con un ancho cómodo de leer (solo en la vista del paciente) */
.block-container { max-width:1120px !important; margin:0 auto !important; }
/* Tarjetas: blancas, sin borde, con una sombra muy suave. Todas iguales. */
[class*="st-key-pmcard_"] { background:#FFFFFF; border-radius:20px; padding:22px 24px 18px !important;
  box-shadow:0 1px 2px rgba(15,23,42,.04), 0 8px 24px rgba(15,23,42,.05); }
[class*="st-key-pmcard_"] p, [class*="st-key-pmcard_"] li { font-size:1.05rem; line-height:1.65; color:#1E293B; }
/* Tarjeta principal: tono suave según el estado (fondo y borde los pone _hero_css) */
[class*="st-key-pmhero_"] { border-radius:24px; padding:28px 30px 16px !important; }
[class*="st-key-pmhero_"] p { font-size:1.1rem; line-height:1.7; color:#1E293B; }
.pm-pill { display:inline-flex; align-items:center; gap:8px; padding:5px 12px; border-radius:999px; background:#FFFFFFB3;
  font-size:.9rem; font-weight:700; }
.pm-pill i { width:10px; height:10px; border-radius:50%; display:inline-block; }
.pm-hero-title { font:800 1.75rem/1.2 'Plus Jakarta Sans',Inter,sans-serif; letter-spacing:-.02em; color:#0F172A; margin:14px 0 6px; }
/* Botones e idioma en azul, discretos */
.st-key-pm .stDownloadButton > button[kind="primary"] { background:#2F5D8A !important; border-color:#2F5D8A !important; color:#fff !important; }
.st-key-pm .stDownloadButton > button[kind="primary"] *, .st-key-pm [data-testid="stDownloadButton"] button[kind="primary"] * { color:#fff !important; }
.st-key-pm .stDownloadButton > button[kind="primary"]:hover { background:#244A6F !important; }
.st-key-pm_logout button { border:none !important; background:transparent !important; box-shadow:none !important;
  color:#475569 !important; font-weight:600; text-decoration:underline; text-underline-offset:3px; }
.st-key-pm_logout button:hover { color:#2F5D8A !important; }
.st-key-pm_lang button[aria-checked="true"], .st-key-pm_lang button[data-selected="true"], .st-key-pm_lang button[kind$="Active"] {
  background:#EEF4FA !important; border-color:#C9DAEC !important; color:#2F5D8A !important; }
.st-key-pm_lang button[aria-checked="true"] p, .st-key-pm_lang button[kind$="Active"] p { color:#2F5D8A !important; }
/* La frase de la decisión: visible, como cierre */
.pm-decide { margin:26px auto 6px; max-width:760px; text-align:center; font-size:1.1rem; line-height:1.6; color:#1E3A5F;
  background:#EEF4FA; border-radius:16px; padding:16px 22px; }
.pm-cal-grid { display:grid; grid-template-columns:repeat(7,1fr); gap:4px; text-align:center; margin-top:4px; }
.pm-cal-grid .h { font-size:.8rem; font-weight:700; color:#64748B; padding:4px 0; }
.pm-cal-grid .d { position:relative; font-size:.95rem; color:#334155; padding:7px 0 9px; border-radius:10px; }
.pm-cal-grid .d.o { color:#CBD5E1; }
.pm-cal-grid .d.t { box-shadow:inset 0 0 0 2px #2F5D8A; font-weight:700; color:#2F5D8A; }
.pm-cal-grid .d.a { background:#EEF4FA; font-weight:700; color:#0F172A; }
.pm-cal-grid .d.a::after { content:""; position:absolute; left:50%; bottom:3px; width:6px; height:6px; margin-left:-3px;
  border-radius:50%; background:#2F5D8A; }
.pm-cal-month { text-align:center; font-weight:700; font-size:1.02rem; color:#0F172A; text-transform:capitalize; padding-top:6px; }
.pm-visit { display:flex; gap:12px; padding:10px 0; border-top:1px solid #EEF1F5; }
.pm-visit:first-child { border-top:none; }
.pm-visit .w { flex:none; width:62px; text-align:center; border-radius:10px; background:#EEF4FA; color:#2F5D8A; padding:6px 0; }
.pm-visit .w b { display:block; font:800 1.2rem/1.1 'Plus Jakarta Sans',Inter,sans-serif; }
.pm-visit .w i { display:block; font-style:normal; font-size:.75rem; font-weight:700; text-transform:uppercase; }
.pm-visit .x { font-size:1rem; line-height:1.45; color:#1E293B; }
.pm-visit .x small { display:block; color:#475569; font-size:.9rem; }
.st-key-pm_cal_prev button, .st-key-pm_cal_next button { min-height:40px !important; padding:0 !important; font-size:1.2rem !important;
  border:none !important; background:#F1F5F9 !important; color:#2F5D8A !important; box-shadow:none !important; }
.st-key-pm_mood button { min-height:48px !important; padding:8px 16px !important; border-radius:999px !important; }
.st-key-pm_mood button p { font-size:1.02rem !important; }
.st-key-pm_mood button[aria-checked="true"], .st-key-pm_mood button[kind$="Active"] {
  background:#EEF4FA !important; border-color:#2F5D8A !important; color:#2F5D8A !important; }
.st-key-pm_mood button[aria-checked="true"] p, .st-key-pm_mood button[kind$="Active"] p { color:#2F5D8A !important; font-weight:700; }
.st-key-pm_notes textarea { font-size:1.05rem !important; line-height:1.55 !important; }
.pm-numbers-off { color:#334155; font-size:1.02rem; line-height:1.55; }
</style>
"""


def _hook(name):
    try:
        import ui_clinico  # de Guillem
        return getattr(ui_clinico, name, None)
    except ImportError:
        return None


def _texts(lang: str) -> dict:
    t = dict(TXT[lang])
    t["preguntas"] = list(ui.PATIENT_QUESTIONS[lang])
    extra = _hook("textos_paciente")
    if extra:
        try:
            t.update({k: v for k, v in extra(lang).items() if v})
        except Exception:  # noqa: BLE001 — si falla lo de Guillem, seguimos con lo nuestro
            pass
    return t


def _fecha(d, t: dict, weekday: bool = False) -> str:
    """«12 de diciembre» / «12 de desembre», «3 d'abril»; con el día de la semana si se pide."""
    d = date.fromisoformat(str(d)[:10])
    m = t["months"][d.month - 1]
    de = "d'" if t["lang"] == "ca" and m[0] in "ao" else "de "
    s = f"{d.day} {de}{m}"
    return f"{t['days'][d.weekday()]}, {s}" if weekday else s


def header(pt: dict, last_visit, lang: str) -> None:
    """Cabecera de la vista del paciente: saludo en lugar del código."""
    t = TXT[lang]
    sub = t["sub"].format(alias=pt["alias"], fecha=_fecha(last_visit, t)) if last_visit else None
    ui.page_header(t["kicker"], t["hello"], sub)


def speak_button(text: str, lang: str, t: dict, key: str) -> None:
    """Botón «Escuchar» que lee el texto con la voz del navegador (Web Speech API).
    Sin internet ni servicios externos. En catalán usa una voz catalana si el ordenador la tiene; si no, castellana."""
    import json
    payload = json.dumps({"text": text, "lang": "ca-ES" if lang == "ca" else "es-ES",
                          "listen": t["listen"], "stop": t["stop"]})
    components.html(f"""
<button id="b" style="display:inline-flex;align-items:center;gap:8px;font:600 16px Inter,Arial,sans-serif;
  padding:10px 18px;min-height:48px;border-radius:12px;border:1px solid #E2E8F0;background:#fff;color:#0F172A;
  cursor:pointer">🔊 <span id="l"></span></button>
<script>
const P = {payload};
const b = document.getElementById('b'), l = document.getElementById('l'), S = window.speechSynthesis;
l.textContent = P.listen;
if (!S) {{ b.disabled = true; b.style.opacity = .5; }}
function pick() {{
  const vs = S.getVoices(), base = P.lang.slice(0, 2);
  return vs.find(v => v.lang && v.lang.replace('_','-').startsWith(P.lang)) ||
         vs.find(v => v.lang && v.lang.startsWith(base)) ||
         vs.find(v => v.lang && v.lang.startsWith('es'));
}}
b.onclick = () => {{
  if (S.speaking) {{ S.cancel(); l.textContent = P.listen; return; }}
  const u = new SpeechSynthesisUtterance(P.text);
  const v = pick(); if (v) {{ u.voice = v; u.lang = v.lang; }} else {{ u.lang = P.lang; }}
  u.rate = 0.92;
  u.onend = u.onerror = () => {{ l.textContent = P.listen; }};
  S.cancel(); S.speak(u); l.textContent = P.stop;
}};
if (S) S.onvoiceschanged = () => {{}};
</script>""", height=60)


def pictograma(n: int) -> str:
    """100 personas en una cuadrícula de 10×10; `n` resaltadas (D3)."""
    n = max(0, min(100, int(round(n))))
    dots = "".join(
        f'<span style="width:16px;height:16px;border-radius:50%;display:inline-block;'
        f'background:{BLUE if i < n else "#E2E8F0"}"></span>' for i in range(100))
    return f'<div style="display:grid;grid-template-columns:repeat(10,16px);gap:7px;margin:6px 0 14px">{dots}</div>'


def _timeline(light, t: dict, lang: str) -> str:
    """Tres pasos en una línea de tiempo, con «Estás aquí» en el que toca (color del estado, no rojo de alarma)."""
    active = {"rojo": 0, "amarillo": 1, "verde": 2}.get(light)
    acc = STATE.get(light, STATE[None])[2]
    cells = []
    for i, name in enumerate(ui.PATIENT_STEPS[lang]):
        on = i == active
        dot = (f'<div style="width:22px;height:22px;border-radius:50%;margin:0 auto;position:relative;z-index:1;'
               f'background:{acc if on else "#FFFFFF"};border:3px solid {acc if on else "#CBD5E1"};'
               f'{f"box-shadow:0 0 0 6px {acc}22;" if on else ""}"></div>')
        tag = (f'<div style="display:inline-block;margin-top:6px;padding:3px 10px;border-radius:999px;background:{acc};'
               f'color:#fff;font-size:.82rem;font-weight:700">{ui.esc(t["here"])}</div>') if on else \
            '<div style="height:27px"></div>'
        cells.append(f'<div style="flex:1;text-align:center">{dot}'
                     f'<div style="margin-top:10px;font-size:1.05rem;font-weight:{700 if on else 500};'
                     f'color:{acc if on else "#475569"}">{ui.esc(name)}</div>{tag}</div>')
    line = ('<div style="position:absolute;left:16.6%;right:16.6%;top:10px;height:3px;background:#E2E8F0;'
            'border-radius:3px"></div>')
    return f'<div style="position:relative;display:flex;padding:6px 0 2px">{line}{"".join(cells)}</div>'


def _hero_css(light) -> str:
    bg, line, _ = STATE.get(light, STATE[None])
    return (f"<style>.st-key-pmhero_{light or 'na'} {{ background:{bg}; border:1px solid {line}; "
            f"box-shadow:0 8px 30px rgba(15,23,42,.05); }}</style>")


def _card(name: str):
    """Tarjeta de la vista del paciente (estilo común: blanca, sin borde, sombra suave)."""
    return st.container(key=f"pmcard_{name}")


def _next_appt_html(appt: dict | None, t: dict) -> str:
    if not appt:
        return f'<div class="pg-note">{ui.esc(t["next_none"])}</div>'
    d = date.fromisoformat(str(appt["day"])[:10])
    left = (d - date.today()).days
    left_txt = t["next_today"] if left == 0 else t["next_tomorrow"] if left == 1 else t["next_left"].format(n=left)
    when = t["next_when"].format(dia=_fecha(d, t, weekday=True), hora=appt["time"])
    return (f'<div class="pm-next"><div class="pm-cal"><i>{ui.esc(t["months"][d.month - 1][:3])}</i><b>{d.day}</b></div>'
            f'<div><div class="pm-next-when">{ui.esc(when[0].upper() + when[1:])}</div>'
            f'<div class="pm-next-left">{ui.esc(left_txt)}</div></div></div>')


def _visit_text(appt: dict, t: dict, light) -> str:
    k = str(appt.get("kind") or "Revisión")
    txt = t["visit"].get(k, k)
    if light == "rojo" and k in ("Revisión", "Hablar de la gastrostomía") and "gastrost" not in txt:
        txt += t["visit_peg"]
    return txt


def _mini_cal_html(year: int, month: int, appt_days: set, t: dict) -> str:
    import calendar
    today = date.today()
    cells = [f'<div class="h">{ui.esc(d)}</div>' for d in t["cal_days"]]
    for wk in calendar.Calendar(firstweekday=0).monthdatescalendar(year, month):
        for d in wk:
            cls = "d" + (" o" if d.month != month else "") + (" a" if d in appt_days else "") + (" t" if d == today else "")
            cells.append(f'<div class="{cls}">{d.day}</div>')
    return f'<div class="pm-cal-grid">{"".join(cells)}</div>'


def _visits_html(appts: list[dict], t: dict, light, n: int = 4) -> str:
    rows = []
    for a in appts[:n]:
        d = date.fromisoformat(str(a["day"])[:10])
        rows.append(f'<div class="pm-visit"><div class="w"><i>{ui.esc(t["wd_short"][d.weekday()])}</i><b>{d.day}</b>'
                    f'<i>{ui.esc(t["months"][d.month - 1][:3])}</i></div>'
                    f'<div class="x">{ui.esc(_visit_text(a, t, light))}<small>{ui.esc(a["time"])}</small></div></div>')
    return "".join(rows)


def _calendar_block(appts: list[dict], t: dict, light) -> None:
    """Mini calendario del mes con los días de visita marcados, flechas para cambiar de mes y la lista de visitas."""
    today = date.today()
    off = st.session_state.get("pm_cal_off", 0)
    m0 = today.month - 1 + off
    year, month = today.year + m0 // 12, m0 % 12 + 1
    days = {date.fromisoformat(str(a["day"])[:10]) for a in appts}
    b1, mid, b2 = st.columns([1, 4, 1], vertical_alignment="center")
    if b1.button("‹", key="pm_cal_prev", width="stretch", disabled=off <= 0):
        st.session_state["pm_cal_off"] = off - 1
        st.rerun()
    mid.markdown(f'<div class="pm-cal-month">{ui.esc(t["months"][month - 1])} {year}</div>', unsafe_allow_html=True)
    if b2.button("›", key="pm_cal_next", width="stretch", disabled=off >= 11):
        st.session_state["pm_cal_off"] = off + 1
        st.rerun()
    st.markdown(_mini_cal_html(year, month, days, t), unsafe_allow_html=True)
    if len(appts) > 1:
        st.markdown(f"<div style='font-weight:700;color:#0F172A;margin:16px 0 4px;font-size:1.02rem'>"
                    f"{ui.esc(t['visits_title'])}</div>{_visits_html(appts, t, light)}", unsafe_allow_html=True)


def _urgent_html(t: dict) -> str:
    urg = "".join(f"<li>{ui.esc(x)}</li>" for x in t["urgent"])
    return f'<div class="pm-urgent" style="margin-top:0"><b>{ui.esc(t["urgent_title"])}</b><ul>{urg}</ul></div>'


def _sheet_name(alias: str, lang: str) -> str:
    """Nombre único para cada descarga (fecha y hora), para no tener que reemplazar la anterior."""
    base = "full_per_a_casa" if lang == "ca" else "hoja_para_casa"
    return f"atempo_{alias}_{base}_{datetime.now():%Y-%m-%d_%H%M}.html"


def _contact_html(t: dict, lang: str, urgent: bool = True) -> str:
    return (f'<div style="color:#475569;font-size:1rem">{ui.esc(t["contact_unit"])}</div>'
            f'<div class="pm-tel"><a href="tel:{CONTACT["tel"].replace(" ", "")}">{ui.esc(CONTACT["tel"])}</a></div>'
            f'<div style="color:#475569;font-size:.98rem">{ui.esc(CONTACT["hours"][lang])} · '
            f'<i>{ui.esc(CONTACT["demo"][lang])}</i></div>'
            f'<div style="color:#1E293B;font-size:1rem;margin-top:10px;line-height:1.5">{ui.esc(t["contact_call"])}</div>'
            + (_urgent_html(t).replace('style="margin-top:0"', '') if urgent else ""))


def _steps_html(steps: list[tuple[str, str]]) -> str:
    return '<div class="pm-proc">' + "".join(
        f'<div class="pm-step"><div class="pm-num">{i}</div><div><b>{ui.esc(k)}</b><span>{ui.esc(v)}</span></div></div>'
        for i, (k, v) in enumerate(steps, 1)) + "</div>"


def _list_html(items: list[str]) -> str:
    return "".join(f'<div class="pg-factor"><span>{ui.esc(x)}</span></div>' for x in items)


def _checks(items: list[str], prefix: str) -> list[str]:
    """Casillas grandes. La clave no depende del idioma: lo marcado se conserva al cambiar de idioma."""
    for i, q in enumerate(items):
        st.checkbox(q, key=f"{prefix}_{i}")
    return [q for i, q in enumerate(items) if st.session_state.get(f"{prefix}_{i}")]


def hoja_casa_html(alias: str, title: str, text: str, t: dict, preguntas: list[str], appt: dict | None,
                   prefs: list[str] | None = None, tube: bool = False, moods: list[str] | None = None,
                   notes: str = "") -> str:
    """Hoja para casa en HTML: se abre en cualquier navegador y se imprime o guarda como PDF."""
    e = ui.esc
    lis = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)  # noqa: E731
    paras = "".join(f"<p>{e(p)}</p>" for p in text.split("\n\n") if p.strip())
    cita = ""
    visits = appt if isinstance(appt, list) else ([appt] if appt else [])
    if visits:
        rows = "".join(f"<li><b>{e(t['next_when'].format(dia=_fecha(a['day'], t, True), hora=a['time']))}</b> · "
                       f"{e(t['visit'].get(str(a.get('kind') or 'Revisión'), str(a.get('kind') or '')))}</li>"
                       for a in visits[:6])
        cita = f"<h2>{e(t['visits_title'])}</h2><ul>{rows}</ul>"
    lang = t["lang"]
    sobre = (f"<h2>{e(t['tube_title'])}</h2><ul>{lis(t['tube'])}</ul>" if tube else
             f"<h2>{e(t['what_title'])}</h2><p>{e(t['que_es'])}</p>"
             f"<h2>{e(t['proc_title'])}</h2><ol>{''.join(f'<li><b>{e(k)}.</b> {e(v)}</li>' for k, v in t['proc'])}</ol>")
    pref = (f"<h2>{e(t['pref_title'])}</h2><ul class='check'>{lis(prefs)}</ul><p>{e(t['pref_note'])}</p>"
            if prefs else "")
    mine = ""
    if moods:
        mine += f"<h2>{e(t['sheet_mood'])}</h2><p class='big'>{e(' · '.join(moods))}</p>"
    if notes and notes.strip():
        mine += f"<h2>{e(t['sheet_notes'])}</h2><div class='notes'>{e(notes.strip()).replace(chr(10), '<br>')}</div>"
    return f"""<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8">
<title>Atempo · {e(alias)}</title>
<style>
body {{font-family: Inter, Arial, sans-serif; color:#0F172A; max-width:720px; margin:40px auto; padding:0 24px;
  font-size:18px; line-height:1.6;}}
h1 {{font-size:28px; margin:0 0 4px;}} h2 {{font-size:21px; margin:28px 0 8px; color:#A6322D;}}
.k {{color:#64748B; font-size:14px; letter-spacing:.08em; text-transform:uppercase;}}
.big {{font-size:20px; font-weight:700;}}
li {{margin-bottom:8px;}} ul.check li {{list-style:none; margin-left:-22px;}} ul.check li:before {{content:"☐  ";}}
.notes {{border:1px solid #CBD5E1; border-radius:12px; padding:14px 18px; background:#F8FAFC;}}
.urg {{border:2px solid #DC2626; border-radius:12px; padding:6px 18px 10px; margin-top:24px;}}
.urg h2 {{color:#A6322D;}}
.foot {{margin-top:32px; padding-top:14px; border-top:1px solid #E2E8F0; color:#475569; font-size:15px;}}
button {{font-size:16px; padding:10px 18px; border-radius:10px; border:1px solid #A6322D; background:#A6322D;
  color:#fff; cursor:pointer;}}
@media print {{ button {{display:none;}} body {{margin:0 auto;}} }}
</style></head><body>
<button onclick="window.print()">{e(t['print'])}</button>
<p class="k">Atempo · {e(alias)}</p>
<h1>{e(title)}</h1>{paras}{cita}
<h2>{e(t['contact_title'])}</h2>
<p class="big">{e(t['contact_unit'])}: {e(CONTACT['tel'])}</p><p>{e(CONTACT['hours'][lang])} · <i>{e(CONTACT['demo'][lang])}</i></p>
<div class="urg"><h2>{e(t['urgent_title'])}</h2><ul>{lis(t['urgent'])}</ul></div>
{sobre}{pref}{mine}
<h2>{e(t['q_title'])}</h2><ul class="check">{lis(preguntas)}</ul>
<h2>{e(t['s_title'])}</h2><ul>{lis(t['senales'])}</ul>
<p class="foot">{e(t['decide'])}</p>
</body></html>"""


def render(*, pt: dict, res: dict, lang: str, narrate, next_appt: dict | None = None,
           appts: list[dict] | None = None) -> None:
    """Pinta la vista del paciente. `narrate(audience, lang) -> texto` la da app.py (narrador con caché).
    `appts` = visitas futuras de la agenda, ordenadas: [{"day": "AAAA-MM-DD", "time": "HH:MM", "kind": "Revisión"}, …].
    `next_appt` (compatibilidad) = la primera, si no se pasa `appts`."""
    appts = list(appts or ([next_appt] if next_appt else []))
    next_appt = appts[0] if appts else None
    t = _texts(lang)
    pr = res["prediction"]
    light = pr["traffic_light"]
    tube = light == "gris"            # ya lleva sonda: otra información (cuidarla), sin decisión pendiente
    title = ui.PATIENT_TITLE[lang][light]
    text = narrate("paciente", lang)
    fam_text = narrate("familia", lang)
    tabs = list(t["tabs"])
    if tube:
        tabs[1] = t["tube_tab"]
    acc = STATE.get(light, STATE[None])[2]

    st.markdown(CSS + _hero_css(light), unsafe_allow_html=True)
    with st.container(key="pm"):
        tab_sit, tab_peg, tab_vis, tab_fam = st.tabs(tabs)

        # ── 1 · Tu situación ────────────────────────────────────────────
        with tab_sit:
            # Dos columnas: a la izquierda el mensaje y lo que significa; a la derecha la agenda y a quién llamar.
            left, right = st.columns([1.75, 1], gap="medium")
            with left:
                with st.container(key=f"pmhero_{light or 'na'}"):
                    st.markdown(f'<span class="pm-pill" style="color:{acc}"><i style="background:{acc}"></i>'
                                f'{ui.esc(t["state"].get(light, ""))}</span>'
                                f'<div class="pm-hero-title">{ui.esc(title)}</div>', unsafe_allow_html=True)
                    st.markdown(text)
                    speak_button(f"{title}. {text}", lang, t, "sit")
                if tube:
                    with _card("ahora"):
                        st.markdown(f"### {t['tube_now']}")
                        st.markdown(_list_html(t["tube_now_txt"]), unsafe_allow_html=True)
                else:
                    with _card("cuando"):
                        st.markdown(f"### {t['when']}")
                        st.markdown(_timeline(light, t, lang), unsafe_allow_html=True)
                    with _card("numeros"):
                        show = st.toggle(t["numbers"], key="pm_numbers")
                        if show:
                            n = round(100 * (pr.get("p_n_12m") or 0))
                            st.markdown(pictograma(n), unsafe_allow_html=True)
                            st.markdown(f"<div style='color:#0F172A;font-size:1.05rem'>{ui.esc(t['picto'].format(n=n))}</div>"
                                        f"<div class='pg-note' style='margin-top:6px'>{ui.esc(t['picto_note'])}</div>",
                                        unsafe_allow_html=True)
                        else:
                            st.markdown(f"<div class='pm-numbers-off'>{ui.esc(t['numbers_help'])}</div>",
                                        unsafe_allow_html=True)
            with right:
                with _card("cita"):   # la próxima cita, arriba: es lo primero que se pregunta
                    st.markdown(f"### {t['next_title']}")
                    st.markdown(_next_appt_html(next_appt, t), unsafe_allow_html=True)
                    if appts:
                        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
                        _calendar_block(appts, t, light)

            # «Si necesitas ayuda»: a lo ancho, debajo de todo, con el teléfono a un lado y el 112 al otro
            st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
            with _card("ayuda"):
                st.markdown(f"### {t['contact_title']}")
                h1, h2 = st.columns([1, 1.25], gap="large")
                h1.markdown(_contact_html(t, lang, urgent=False), unsafe_allow_html=True)
                h2.markdown(_urgent_html(t), unsafe_allow_html=True)

        # ── 2 · La gastrostomía (o «Tu sonda» si ya la lleva) ───────────
        with tab_peg:
            if tube:
                with _card("sonda"):
                    st.markdown(f"### {t['tube_title']}")
                    st.markdown(_list_html(t["tube"]), unsafe_allow_html=True)
                    speak_button(f"{t['tube_title']}. " + " ".join(t["tube"]), lang, t, "tube")
            else:
                with _card("que_es"):
                    st.markdown(f"### {t['what_title']}")
                    st.markdown(f"<div style='font-size:1.1rem;line-height:1.7;color:#1E293B'>{ui.esc(t['que_es'])}</div>",
                                unsafe_allow_html=True)
                    speak_button(f"{t['what_title']} {t['que_es']} {t['proc_title']}. "
                                 + " ".join(f"{k}: {v}" for k, v in t["proc"]), lang, t, "peg")
                st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
                for col, (k, v) in zip(st.columns(3, gap="medium"), t["keys"]):
                    col.markdown(f"<div class='pm-key'><b>{ui.esc(k)}</b><span>{ui.esc(v)}</span></div>",
                                 unsafe_allow_html=True)
                st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
                with _card("proceso"):
                    st.markdown(f"### {t['proc_title']}")
                    st.markdown(_steps_html(t["proc"]), unsafe_allow_html=True)

        # ── 3 · Preparar la visita ──────────────────────────────────────
        prefs: list[str] = []
        moods: list[str] = []
        notes = ""
        with tab_vis:
            c1, c2 = st.columns([1.2, 1], gap="medium")
            with c1:
                with _card("preguntas"):
                    st.markdown(f"### {t['q_title']}")
                    st.markdown(f"<div class='pg-note' style='margin-bottom:8px'>{ui.esc(t['q_help'])}</div>",
                                unsafe_allow_html=True)
                    marked = _checks(t["q_tube"] if tube else t["preguntas"], "pm_qt" if tube else "pm_q")
                if not tube:
                    with _card("prefs"):
                        st.markdown(f"### {t['pref_title']}")
                        st.markdown(f"<div class='pg-note' style='margin-bottom:8px'>{ui.esc(t['pref_help'])}</div>",
                                    unsafe_allow_html=True)
                        prefs = _checks(t["prefs"], "pm_pref")
                        st.markdown(f"<div class='pm-pref-note'>{ui.esc(t['pref_note'])}</div>", unsafe_allow_html=True)
            with c2:
                with _card("sentir"):
                    st.markdown(f"### {t['mood_title']}")
                    st.markdown(f"<div class='pg-note' style='margin-bottom:8px'>{ui.esc(t['mood_help'])}</div>",
                                unsafe_allow_html=True)
                    # Botones para pulsar (nada que escribir). Se guarda el índice: sobrevive al cambio de idioma.
                    sel = st.pills(t["mood_title"], list(range(len(t["moods"]))), selection_mode="multi", key="pm_mood",
                                   format_func=lambda i: t["moods"][i], label_visibility="collapsed") or []
                    moods = [t["moods"][i] for i in sel]
                with _card("notas"):
                    st.markdown(f"### {t['notes_title']}")
                    st.markdown(f"<div class='pg-note' style='margin-bottom:8px'>{ui.esc(t['notes_help'])}</div>",
                                unsafe_allow_html=True)
                    notes = st.text_area(t["notes_title"], key="pm_notes", height=140, placeholder=t["notes_ph"],
                                         label_visibility="collapsed")
                    st.markdown(f"<div class='pg-note'>{ui.esc(t['notes_private'])}</div>", unsafe_allow_html=True)
                with _card("senales"):
                    st.markdown(f"### {t['s_title']}")
                    st.markdown(_list_html(t["senales"]), unsafe_allow_html=True)

        # ── 4 · Para la familia ─────────────────────────────────────────
        with tab_fam:
            c1, c2 = st.columns([1.4, 1], gap="medium")
            with c1:
                with _card("familia"):
                    st.markdown(f"### {t['family']}")
                    st.markdown(fam_text)          # markdown: respeta las listas del narrador
                    speak_button(fam_text.replace("- ", ""), lang, t, "fam")
                with _card("recursos"):
                    st.markdown(f"### {t['res_title']}")
                    st.markdown("".join(f'<a class="pm-res" href="{u}" target="_blank" rel="noopener">'
                                        f'<b>{ui.esc(n)} ↗</b><span>{ui.esc(d)}</span></a>' for n, d, u in t["res"]),
                                unsafe_allow_html=True)
            with c2, _card("hoja"):
                st.markdown(f"### {t['sheet_title']}")
                st.markdown(f"<div class='pg-note' style='margin-bottom:12px'>{ui.esc(t['sheet_help'])}</div>",
                            unsafe_allow_html=True)
                hook = _hook("render_hoja_casa")
                if hook:
                    hook(pt, res, lang)
                else:
                    qs = t["q_tube"] if tube else t["preguntas"]
                    st.download_button(t["sheet"], type="primary", width="stretch",
                                       data=hoja_casa_html(pt["alias"], title, text, t, marked or qs, appts,
                                                           prefs, tube, moods, notes),
                                       file_name=_sheet_name(pt["alias"], lang), mime="text/html")

        st.markdown(f"<div class='pm-decide'>{ui.esc(t['decide'])}</div>", unsafe_allow_html=True)
