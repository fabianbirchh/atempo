# Paper de Atempo (borrador)

Maquetación al estilo de los artículos de Interspeech: A4, dos columnas, Times 9 pt, referencias IEEE.

- `atempo_paper.tex`: el texto (en inglés). Lo pendiente está marcado como `[TODO: …]`.
- `atempo_paper.pdf`: la versión compilada.
- Las figuras se generan con `make_figures.py` desde los informes de `../reports/`.

Compilar desde esta carpeta: `pdflatex atempo_paper.tex` (dos veces) o `tectonic atempo_paper.tex`.
En Overleaf: sube esta carpeta tal cual (las figuras están dentro).

`make_figures.py` dibuja las dos figuras en inglés a partir de los informes agregados (`reports/umbrales_a_tiempo_proact.json` y `reports/efectos_clinicos_proact.json`), sin datos de pacientes.

**Revisión clínica (12/12):** Jaime Aboal reescribió el resumen (estructurado), la introducción, la discusión, las limitaciones y las conclusiones, y actualizó las referencias (guías EAN 2024 y PACTALS 2025, Son 2024, Schneck 2025, Arguedas 2025). Métodos y resultados son los nuestros, con las cifras corregidas contra `reports/`: la prueba se puntuó con tres versiones del modelo, el 67 % del rojo es por visitas, el bosque aleatorio es algo mejor en sonda (+0,007), la pendiente de calibración (1,15) y la comparación entre épocas no es una validación externa.

**PRO-ACT:** sus condiciones piden enviar el manuscrito al NCRI (mghproact@mgb.org) antes de mandarlo a una revista o congreso.

Solo cifras agregadas de los informes de `reports/`; ningún dato de pacientes.
