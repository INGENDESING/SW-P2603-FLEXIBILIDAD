# Paquete D. Gómez (carpeta 22) — DOCS-192 → DOCS-207

Carpeta fuente: `22 ANALISIS FLEXIBILIDAD IN GENIERO DAVID GOMEZ/<SUB>/<SUB>/*.OUT` (16 subcarpetas). Modelos del Ing. D. Gómez en **CAESAR II v15 (Ver.15.00.00.0405)**, **ASME B31.3-2022** (PCF 220: **B31.3-2024**), unidades SI-Bar (MPa). Informes en `informes D.Gomez/<ID>/` (generados 2026-11-30).

Firmas (instrucción del usuario 2026-11-30): Elaboró **D.GOMEZ** 05/11/2026 · Revisó **F.NAVIA** 06/11/2026 · Aprobó **H.ROSERO** 06/11/2026 · R0 06/11/2026.

## Tabla verdad (.OUT; todos PASSED)

| ID | DOCS | HYD | SUS | EXP | Gobierna | Pág. |
|---|---|---|---|---|---|---|
| PCF 202 | 192 | 17.3 % @128 | **30.1 % @738** | 28.7 % @370 | SUS | 44 |
| PCF 203 | 193 | 29.1 % @428 | **51.5 % @428** | 16.9 % @198 | SUS | 43 |
| PCF 204 | 194 | 23.9 % @50 | **37.2 % @50** | 29.8 % @288 | SUS | 36 |
| PCF 205 | 195 | 13.5 % @270 | **24.0 % @270** | 9.9 % @90 | SUS | 30 |
| PCF 206 | 196 | 17.6 % @398 | 32.3 % @398 | **41.6 % @50** | EXP | 36 |
| PCF 207 | 197 | 30.8 % @158 | **54.0 % @158** | 43.2 % @10 | SUS | 32 |
| PCF 208 | 198 | 13.9 % @178 | **20.3 % @178** | 16.6 % @2000 | SUS | 32 |
| PCF 209 | 199 | 18.0 % @40 | **29.7 % @40** | 9.8 % @130 | SUS | 33 |
| PCF 210 | 200 | 14.0 % @230 | **25.1 % @230** | 10.0 % @48 | SUS | 30 |
| PCF 211 | 201 | 16.0 % @130 | **23.6 % @130** | 11.5 % @240 | SUS | 31 |
| PCF 212 | 202 | 28.8 % @158 | **48.6 % @158** | 24.4 % @168 | SUS | 36 |
| PCF 220 | 203 | — (no impreso) | **29.7 % @570** | 22.3 % @300 | SUS | 31 |
| PCF 306 | 204 | 40.3 % @330 | **84.0 % @330** | 51.1 % @80 | SUS | 38 |
| PCF 307 | 205 | 26.0 % @98 | **49.7 % @98** | 23.3 % @80 | SUS | 32 |
| TAG 059 (PMTUB1-059) | 206 | 17.2 % @88 | 28.0 % @88 | **66.6 % @99** | EXP | 32 |
| TAG 120 (PMTUB6-120-6) | 207 | 20.2 % @448 | 37.5 % @448 | **40.5 % @520** | EXP | 41 |

Condiciones del modelo (no son las bases congeladas DML): T1 = 90 °C (tramos a 85 °C; PCF 203 con 65 °C / 997 kg/m³), P1 = 6 bar, PHyd = 9 bar, A312 TP304L (Sh = 115 MPa, Sy = 172 MPa), CA = 1.0 mm, fluido 969 kg/m³, ambiente 21.1 °C.

## Peculiaridades

- Sin CODE COMPLIANCE global: veredicto por caso (HYD/SUS/EXP); gobernante = máx. ratio.
- Hallazgos de modelo y tratamiento de imágenes por línea: `informes D.Gomez/_hallazgos_QA.md` (interno). Guía de redacción: `informes D.Gomez/_guia_rollout.md`.
- Mapas «Code Stress by Percent» de los Word: en la mayoría NO corresponden al caso gobernante → vistas del modelo. Imágenes de PCF 207 y PCF 220 son de otra revisión → excluidas.
- Job names internos inconsistentes (203 «PRUEBA1 REV 1»; 220 «PCF 202 REV 4») — no aparecen en los informes.
- No incluidas en el dashboard.

Ver [[60-Pendientes/Pendientes y bloqueos]] y [[30-Decisiones/Decisiones y lecciones]].
