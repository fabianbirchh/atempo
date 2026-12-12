# Paper de Atempo (borrador)

Maquetación al estilo de los artículos de Interspeech: A4, dos columnas, Times 9 pt, referencias IEEE.

- `atempo_paper.tex`: el texto (en inglés). Lo pendiente está marcado como `[TODO: …]`.
- `atempo_paper.pdf`: la versión compilada.
- Las figuras se generan con `make_figures.py` desde los informes de `../reports/`.

Compilar desde esta carpeta: `pdflatex atempo_paper.tex` (dos veces).
En Overleaf: sube esta carpeta tal cual (las figuras están dentro).

`make_figures.py` dibuja las dos figuras en inglés a partir de los informes agregados (`reports/umbrales_a_tiempo_proact.json` y `reports/efectos_clinicos_proact.json`), sin datos de pacientes.

**PRO-ACT:** sus condiciones piden enviar el manuscrito al NCRI (mghproact@mgb.org) antes de mandarlo a una revista o congreso.

Solo cifras agregadas de los informes de `reports/`; ningún dato de pacientes.
