# data/

| Carpeta | Contenido | ¿Se sube a GitHub? |
|---|---|---|
| `raw/` | Datos originales (PRO-ACT o los que facilite el IDIBELL) | **NO, nunca** |
| `processed/` | Tablas derivadas de los datos reales (eventos, variables por visita) | **NO, nunca** |
| `synthetic/` | Datos sintéticos con el mismo formato que PRO-ACT, para desarrollar y para la demo pública | Sí |

## Normas
1. Los datos reales **no salen del portátil de quien tiene acceso**. Las condiciones de PRO-ACT prohíben compartir el acceso y divulgar los datos.
2. **No se usan asistentes de IA públicos con los datos reales** (lo prohíbe el acuerdo de IA de PRO-ACT). Desarrollad y depurad con `synthetic/`; los datos reales los ejecuta solo quien tiene la cuenta.
3. Para pedir ayuda con un error, pegad el mensaje de error, **nunca filas de datos**.
4. Cuando se use otra fuente abierta, indicad su origen en `docs/03_datos.md`, tal como piden las bases.
