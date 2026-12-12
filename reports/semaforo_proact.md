# Nivel de alerta con dos umbrales · modelo v6 · datos: raw

Cada color tiene una misión:

| Color | Misión | Regla (riesgo de sonda a 6 meses y ventana segura) |
|---|---|---|
| 🔴 Rojo | **Actuar**: plantear la gastrostomía | riesgo ≥ **20 %** (llegar tarde es 4 veces peor que adelantarse) o ventana ≤ 3 meses |
| 🟡 Amarillo | **Que no se escape nadie**: abrir la conversación y revisar pronto | riesgo ≥ **9.0 %** o ventana ≤ 6 meses |
| 🟢 Verde | Seguimiento habitual | lo demás |

El umbral amarillo es el más alto con el que rojo + amarillo detecta al menos al **90 %**
de quienes necesitarán sonda en 6 meses. **Se eligió con los pacientes de entrenamiento** y se mide
una sola vez en prueba (partición por paciente). Sensibilidad y valores predictivos con censura
(Aalen-Johansen). Visitas = visitas sin sonda todavía.

## Resultado en prueba

| grupo          |   visitas | % rojo   | % amarillo   | % verde   | detecta (rojo)   | detecta (rojo + amarillo)   | aciertan los rojos   | verde sin sonda a 6 m   |
|:---------------|----------:|:---------|:-------------|:----------|:-----------------|:----------------------------|:---------------------|:------------------------|
| Todos          |     13942 | 19 %     | 20 %         | 60 %      | 71 %             | 94 %                        | 37 %                 | 99 %                    |
| Inicio bulbar  |      2355 | 53 %     | 25 %         | 22 %      | 88 %             | 98 %                        | 42 %                 | 98 %                    |
| Inicio espinal |     10738 | 11 %     | 19 %         | 70 %      | 54 %             | 90 %                        | 31 %                 | 99 %                    |

- **«detecta»**: de quienes necesitaron sonda en los 6 meses siguientes, a cuántos había avisado ese color.
- **«aciertan los rojos»**: de las visitas en rojo, cuántas necesitaron sonda en 6 meses.
- **«verde sin sonda a 6 m»**: de las visitas en verde, cuántas no la necesitaron (tranquilidad del verde).

**En una frase:** el rojo detecta al 71 % y el nivel de alerta completo (rojo + amarillo) al
**94 %** (inicio espinal 90 %, bulbar
98 %); en verde quedan el 60 % de las visitas, y
el 99 % de ellas no necesitó sonda en 6 meses.

## Antes: el nivel de alerta anterior

Amarillo = riesgo ≥ 10 % (la mitad del rojo), o riesgo a 12 m ≥ 20 %, o ventana ≤ 6 meses,
o «la respiración llegará antes» con ventana ≤ 12 meses. Esta última regla, por sí sola, ponía en amarillo
cerca del 41 % de las visitas: en PRO-ACT la respiración llega antes en la mayoría. Ahora «¿cuál llega
antes?» se explica en la ficha y no cambia el color.

| grupo          |   visitas | % rojo   | % amarillo   | % verde   | detecta (rojo)   | detecta (rojo + amarillo)   | aciertan los rojos   | verde sin sonda a 6 m   |
|:---------------|----------:|:---------|:-------------|:----------|:-----------------|:----------------------------|:---------------------|:------------------------|
| Todos          |     13942 | 19 %     | 49 %         | 32 %      | 71 %             | 99 %                        | 37 %                 | 99 %                    |
| Inicio bulbar  |      2355 | 53 %     | 36 %         | 11 %      | 88 %             | 100 %                       | 42 %                 | 100 %                   |
| Inicio espinal |     10738 | 11 %     | 52 %         | 38 %      | 54 %             | 98 %                        | 31 %                 | 99 %                    |

## En entrenamiento (donde se eligió)

| grupo          |   visitas | % rojo   | % amarillo   | % verde   | detecta (rojo)   | detecta (rojo + amarillo)   | aciertan los rojos   | verde sin sonda a 6 m   |
|:---------------|----------:|:---------|:-------------|:----------|:-----------------|:----------------------------|:---------------------|:------------------------|
| Todos          |     54883 | 19 %     | 20 %         | 61 %      | 68 %             | 90 %                        | 35 %                 | 98 %                    |
| Inicio bulbar  |      8897 | 52 %     | 25 %         | 23 %      | 84 %             | 97 %                        | 40 %                 | 96 %                    |
| Inicio espinal |     42949 | 11 %     | 19 %         | 70 %      | 53 %             | 84 %                        | 30 %                 | 98 %                    |

## Si cambia la relación de daños (solo el rojo; prueba)

| llegar tarde es… veces peor   | umbral rojo   | % visitas en rojo   | detecta (rojo)   | aciertan los rojos   |
|:------------------------------|:--------------|:--------------------|:-----------------|:---------------------|
| 2:1                           | 33 %          | 13 %                | 53 %             | 43 %                 |
| 3:1                           | 25 %          | 16 %                | 63 %             | 40 %                 |
| 4:1                           | 20 %          | 19 %                | 71 %             | 37 %                 |
| 6:1                           | 14 %          | 25 %                | 80 %             | 33 %                 |
| 9:1                           | 10 %          | 31 %                | 90 %             | 29 %                 |

## Curva de decisión

Usar el modelo aporta más que «plantearla a todos» o «a nadie» con umbrales entre
**2 %** y **40 %** (riesgo de sonda a 6 meses, prueba). Los dos umbrales del
nivel de alerta (9.0 % y 20 %) caen dentro de ese rango.

|   umbral |   modelo |   todos |   ninguno | aporta   |
|---------:|---------:|--------:|----------:|:---------|
|     0.02 |   0.0895 |  0.0835 |         0 | True     |
|     0.04 |   0.0838 |  0.0644 |         0 | True     |
|     0.06 |   0.0795 |  0.0444 |         0 | True     |
|     0.08 |   0.0734 |  0.0237 |         0 | True     |
|     0.1  |   0.0675 |  0.002  |         0 | True     |
|     0.12 |   0.0617 | -0.0207 |         0 | True     |
|     0.14 |   0.0566 | -0.0444 |         0 | True     |
|     0.16 |   0.0519 | -0.0693 |         0 | True     |
|     0.18 |   0.0475 | -0.0954 |         0 | True     |
|     0.2  |   0.0445 | -0.1228 |         0 | True     |
|     0.22 |   0.0415 | -0.1516 |         0 | True     |
|     0.24 |   0.0368 | -0.1819 |         0 | True     |
|     0.26 |   0.0344 | -0.2138 |         0 | True     |
|     0.28 |   0.0323 | -0.2475 |         0 | True     |
|     0.3  |   0.0292 | -0.2832 |         0 | True     |
|     0.32 |   0.0272 | -0.3209 |         0 | True     |
|     0.34 |   0.0248 | -0.3609 |         0 | True     |
|     0.36 |   0.0216 | -0.4035 |         0 | True     |
|     0.38 |   0.0204 | -0.4487 |         0 | True     |
|     0.4  |   0.0189 | -0.497  |         0 | True     |
