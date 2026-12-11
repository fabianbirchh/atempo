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

7. **El narrador LLM no decide ni sabe medicina.** Solo redacta la salida del modelo; *prompt* cerrado, comprobación automática de que las cifras coinciden y plantillas como plan B.
8. **Minimización de datos hacia APIs externas (Gemini):** solo la salida estructurada del modelo, **sin nombre, historia clínica ni fechas exactas**; **nunca datos de PRO-ACT**. Para máxima privacidad, narrador local (Ollama).
9. **Modelo adaptativo con control:** una versión nueva solo sustituye a la vigente si no empeora, con **aprobación humana**, historial de versiones y posibilidad de volver atrás; cada predicción guarda qué versión la hizo. En uso real, cada cambio requeriría validación clínica y el marco regulatorio de software sanitario.

## Limitaciones que diremos abiertamente

- **Población de ensayo:** los pacientes de PRO-ACT son seleccionados (más jóvenes y de progresión más lenta que en la consulta). Los resultados pueden no trasladarse tal cual.
- **Población de ensayo (en cifras, según el IDIBELL):** los criterios de entrada excluyen de media al 60 % de pacientes; la supervivencia mediana en ensayo es de 3,9 años frente a 2,6 en el registro poblacional. El modelo puede aprender una ELA más lenta y menos bulbar que la de la consulta.
- **Eventos deducidos:** N y R se deducen de la escala, no son la fecha real de la intervención o del inicio de VNI.
- **La etiqueta es una decisión, no biología:** el ítem 3 ≤ 1 o el 12 ≤ 3 dicen que el paciente *recibió* sonda o BiPAP, lo cual depende de la práctica del centro, la época y sus preferencias. Un modelo que aprende la práctica de ayer puede perpetuar sus retrasos. Por eso añadimos el análisis de "necesidad" y la decisión final es siempre compartida.
- **Abandonos que no son al azar:** en los ensayos se va más quien empeora.
- **Seguimiento corto:** los ensayos duran poco; las predicciones a largo plazo son menos fiables.
- **Prototipo de 40 horas:** necesitaría validación externa con datos de práctica clínica (p. ej. de Bellvitge) antes de cualquier uso real.

## Comprobaciones que haremos

- [ ] Rendimiento por **sexo, edad y tipo de inicio** (¿funciona igual para todos?).
- [ ] **Análisis de sensibilidad** con definiciones alternativas de eventos.
- [ ] Revisión de los textos de la vista paciente con el IDIBELL o un mentor clínico.
- [ ] Probar el narrador con casos límite (riesgo muy alto, datos incompletos) y verificar que no inventa cifras ni recomendaciones.
- [ ] Confirmar con el IDIBELL que usar un LLM (externo o local) para redactar resultados es aceptable.
