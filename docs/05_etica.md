# 05 · Caso médico: cómo lo abordamos con responsabilidad

## Principios

1. **Apoyo a la decisión, no decisión.** El neurólogo decide junto al paciente. La herramienta anticipa y abre la conversación. Debe verse en la interfaz y decirse en la presentación.
2. **Siempre con incertidumbre.** Rangos y probabilidades, nunca fechas exactas ("el 14 de marzo necesitará sonda" ❌).
3. **Calibración antes que precisión.** En clínica, un 40 % tiene que significar 40 %.
4. **Explicable.** Si no podemos explicar por qué el modelo avisa, el médico no debería fiarse.
5. **Comunicación cuidadosa con el paciente.** La ELA no tiene cura:
   - lenguaje sencillo y orientado a la acción;
   - sin porcentajes alarmantes ni curvas de supervivencia;
   - recordar siempre que hable con su equipo médico.
6. **Privacidad.** Datos solo en local; nada de datos reales en GitHub ni en herramientas de IA; cumplimiento de las condiciones de PRO-ACT.

## Limitaciones que diremos abiertamente

- **Población de ensayo:** los pacientes de PRO-ACT son seleccionados (más jóvenes y de progresión más lenta que en la consulta). Los resultados pueden no trasladarse tal cual.
- **Eventos deducidos:** N y R se deducen de la escala, no son la fecha real de la intervención o del inicio de VNI.
- **Seguimiento corto:** los ensayos duran poco; las predicciones a largo plazo son menos fiables.
- **Prototipo de 40 horas:** necesitaría validación externa con datos de práctica clínica (p. ej. de Bellvitge) antes de cualquier uso real.

## Comprobaciones que haremos

- [ ] Rendimiento por **sexo, edad y tipo de inicio** (¿funciona igual para todos?).
- [ ] **Análisis de sensibilidad** con definiciones alternativas de eventos.
- [ ] Revisión de los textos de la vista paciente con el IDIBELL o un mentor clínico.
