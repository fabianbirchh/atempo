# 12 · La voz (VOC-ALS): ¿avisa antes de que falle la deglución?

`VOC-ALS.xlsx`, recibido del IDIBELL por Slack: **102 personas con ELA + 51 controles sanos**, una sola visita. Incluye medidas acústicas de vocales, sílabas y habla, la ALSFRS-R por ítems, FVC, estadio de King y el cuestionario **Cantagallo** de disartria, que rellena el propio paciente.

- Resultados completos y reproducibles: [reports/voc_als.md](../reports/voc_als.md). Se generan con `python tools/analyze_voc.py`, a partir de `data/voc/VOC-ALS.xlsx`, que no se sube.
- Analizado el 11/12 con IA, con autorización de la organización.

## En tres frases

1. **La voz distingue la ELA de los controles de forma moderada (AUC 0,70).** Lo que más pesa es la **variabilidad de la frecuencia fundamental (F0)**, sobre todo en las sílabas PA/TA/KA (AUC 0,70).
2. **Dentro de la ELA, las medidas acústicas se relacionan poco con la deglución.** Las correlaciones son de |ρ| ≤ 0,27 y, para detectar ítem 3 ≤ 3, el AUC es 0,63 frente a 0,54 solo con edad y sexo.
3. **Lo que sí funciona es preguntar al paciente por su voz.** El cuestionario Cantagallo se correlaciona con la deglución (ρ = −0,63) y la detecta con **AUC 0,84**.

## Qué hacemos con esto en PEGasus

- **No entra en el modelo de tiempo.** Es una sola visita por persona y no está enlazado con PRO-ACT.
- **Idea de producto (línea futura):** un **cuestionario de voz de 2 minutos en casa** (tipo Cantagallo) entre visitas, más una grabación opcional. Si empeora, la app propone **adelantar la revisión** antes de que caiga el ítem 3.
- **Limitaciones:**
  - 102 personas;
  - una sola visita;
  - casi nadie con deglución muy afectada (2 con ítem 3 ≤ 1, 1 con gastrostomía);
  - hay que validarlo de forma prospectiva.
