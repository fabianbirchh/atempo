# 16 · Identidad: Atempo

<p><img src="../assets/brand/atempo-logo.svg" alt="Atempo" height="56"></p>

> Decidido el 12/12. Sustituye a **PEGasus** en todo lo que se ve (app, README, presentación, Devpost).
> El paquete de Python sigue llamándose `pegasus` hasta después de la hackathon, para no romper las ramas abiertas.

## 1. El nombre

**Atempo** se entiende en los tres idiomas que nos importan:

| Idioma | Lectura | Qué dice del producto |
|---|---|---|
| Catalán | *a temps* | Llegar a tiempo a la gastrostomía: el reto de La Marató, en su idioma |
| Castellano | *a tiempo* | Lo mismo, para el resto del equipo médico y del jurado |
| Música | *a tempo* | «Volver al ritmo original»: recuperar el control del ritmo de las decisiones |

Se escribe **Atempo** en el texto (mayúscula inicial) y **atempo** en el logotipo (minúsculas). Nunca «AteMpo», «A Tempo» ni «ATEMPO».

## 2. Qué decimos

| Uso | Catalán | Castellano |
|---|---|---|
| **Lema** | *Menjar i respirar, a temps.* | *Comer y respirar, a tiempo.* |
| **Descripción** | El moment just per a la gastrostomia en l'ELA. | El momento justo para la gastrostomía en la ELA. |
| **Pitch en una frase** | En l'ELA hi ha dos rellotges: el de menjar i el de respirar. Atempo et diu quin sonarà primer i quant temps queda per decidir. | En la ELA hay dos relojes: el de comer y el de respirar. Atempo te dice cuál sonará primero y cuánto margen queda para decidir. |
| **Para pacientes** | Una ajuda per parlar-ne a temps amb el teu equip. | Una ayuda para hablarlo a tiempo con tu equipo. |

**Promesa:** ni demasiado pronto, ni demasiado tarde. **Apoyo a la decisión: decide el equipo médico con la persona.**

## 3. El símbolo

<p><img src="../assets/brand/atempo-mark.svg" alt="Símbolo" height="72"></p>

Un anillo, como un reloj, hecho de **dos arcos**:

- **rojo IDIBELL** = comer (deglución, nutrición, evento N);
- **azul profundo** = respirar (función respiratoria, VNI, evento R).

Los dos arcos dejan un **hueco**: es la **ventana segura**, el tiempo en que la gastrostomía todavía es segura. El **punto** rojo oscuro dentro del hueco es **el momento justo** para decidir.

Archivos en [`assets/brand/`](../assets/brand/):

| Archivo | Para qué |
|---|---|
| `atempo-logo.svg` | Logotipo completo sobre fondo claro (README, app, diapositivas) |
| `atempo-logo-dark.svg` | Logotipo sobre fondo oscuro |
| `atempo-mark.svg` | Solo el símbolo (avatar, icono, barra lateral contraída) |
| `atempo-favicon.svg` | Pestaña del navegador |
| `atempo-cover.svg` | Portada 1200 × 630 para Devpost y redes |

**No:** deformar, cambiar los colores de los arcos, girar el símbolo, ponerle sombras o usar el caballo 🐴 (era de PEGasus).

## 4. Colores

| Nombre | Hex | Uso |
|---|---|---|
| **Tinta** | `#0F172A` | Texto, fondos oscuros |
| **Atempo** (rojo IDIBELL) | `#A6322D` | Color principal: botones, enlaces, menú activo. También es **comer**: curva N y arco del símbolo |
| **Rojo oscuro** | `#7E2420` | El punto del símbolo (el momento justo) |
| **Respirar** (azul profundo) | `#2F5D8A` | Todo lo de respiración: curva R y arco del símbolo |
| **Niebla** | `#F6F7F9` | Fondo de la app y del favicon |
| **Blanco** | `#FFFFFF` | Tarjetas |

Sobre fondo oscuro (`atempo-logo-dark.svg`, portada) se usan tonos claros de los mismos colores: comer `#E8867F`, respirar `#8DB3DB`, punto `#F4C7C3`.

**Regla de oro:** hay **un solo color de acento**. La prioridad clínica no se pinta con los tres colores de un semáforo, sino con la **intensidad del rojo**: rojo lleno = plantear gastrostomía, rojo suave = vigilar de cerca, gris = estable o con sonda. Así una alerta se distingue por lo intensa que es, no por un color nuevo.

## 5. Tipografía

- **Logotipo y titulares:** *Plus Jakarta Sans* (gratuita, Google Fonts), negrita, con el espaciado algo cerrado.
- **Texto:** la sans serif del sistema (en la app, la de Streamlit). Si se puede elegir, *Inter*.
- Cifras clínicas siempre con unidad y sin decimales falsos: «65 % del teórico», «≈ 5 meses».

## 6. Tono

| Para | Cómo hablamos | Ejemplo |
|---|---|---|
| **Neurólogo** | Preciso, con cifras e incertidumbre, sin adornos | «Riesgo de sonda: 38 % a 6 meses (confianza media: falta el peso).» |
| **Paciente** | Cálido, sin porcentajes, orientado a la conversación | «Es un buen momento para hablar de la gastrostomía con tu equipo.» |
| **Familia** | Práctico: qué observar y qué preguntar | «Apuntad si tose al comer o beber.» |
| **Jurado** | Claro y con una idea fuerte: los dos relojes | «Atempo te dice cuál sonará primero.» |

Siempre: «apoyo a la decisión», nunca «el modelo decide». Nunca «esperanza de vida» ni pronóstico de supervivencia para pacientes y familia.

## 7. Dónde está aplicada

- **App:** tema en `.streamlit/config.toml`, logotipo y favicon en `app/app.py`, colores N y R en `src/pegasus/viz.py`.
- **README** y **docs:** nombre nuevo; este documento.
- **Pendiente:** diapositiva y Devpost (domingo), con la portada `atempo-cover.svg`; renombrar el repositorio de GitHub.
