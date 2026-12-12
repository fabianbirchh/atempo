# Paper de Atempo (borrador)

Maquetación al estilo de los artículos de Interspeech: A4, dos columnas, Times 9 pt, referencias IEEE.

- `atempo_paper.tex`: el texto (en inglés). Lo pendiente está marcado como `[TODO: …]`.
- `atempo_paper.pdf`: la versión compilada.
- Las figuras se leen de `../reports/figures/`, así que se actualizan cuando se regeneran los informes.

Compilar desde esta carpeta: `pdflatex atempo_paper.tex` (dos veces).
En Overleaf: sube esta carpeta y las dos figuras de `reports/figures/` (`final_calibracion_proact.png`, `aviso_temprano_proact.png`).

`make_figures.py` dibuja en inglés la figura de umbrales (`fig_timely_thresholds.png`) a partir de `reports/umbrales_a_tiempo_proact.json`, sin datos de pacientes. La figura 1 (calibración y aviso temprano) aún está en castellano: hay que regenerarla con los datos reales.

**PRO-ACT:** sus condiciones piden enviar el manuscrito al NCRI (mghproact@mgb.org) antes de mandarlo a una revista o congreso.

Solo cifras agregadas de los informes de `reports/`; ningún dato de pacientes.
