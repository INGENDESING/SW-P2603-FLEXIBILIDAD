# Decisiones y lecciones

Registro de por qué se hizo cada cosa y errores ya resueltos. **Consultar antes de proponer cambios** para no repetir caminos descartados.

## Decisiones vigentes

- **Dashboard estático sin backend** (HTML + JSON): páginas individuales por URL param `?id=SIM-XXX`. Badge "SIN DATOS" gris cuando falta compliance — NUNCA pintar FAILED por datos faltantes (`typeof passed === 'boolean'`).
- **Assets autocontenidos**: el parser copia isométricos, gráficos, .md y logos dentro de `dashboard/assets/` → rutas relativas, funciona local y en Pages.
- **Informes: 8 PDF independientes** (D2), arquitectura **híbrida script+LLM** (D3): Python extrae números del .md, el LLM redacta prosa. Los números no se alucinan.
- **Codificación de informes**: `I24.104-PP30-PP01-P-DOCS-18X`, consecutivo desde 180 en orden SIM (SIM-002→180 … SIM-012→187). **Renumerado 2026-09-04 por instrucción del usuario** (antes desde 200): se actualizaron `\documentcode` en `datos_proyecto.tex`, el código en `06_alcance.tex`, los jobname y los nombres de PDF (los DOCS-20X fueron eliminados). Sin resumen ejecutivo (el informe ES el resumen); `02_resumen.tex` queda vacío.
- **Membrete de la plantilla**: se conserva el **layout original** (el rediseño geométrico 2026-09-02 fue REVERTIDO por el usuario). Lección: cambios estéticos de layout se proponen con render previo y esperan aprobación explícita.
- **Membrete tipografía uniforme 9pt, código en UNA línea (2026-09-04, aprobado por el usuario)**: TODO el texto del membrete usa `\headerfont` = `\fontsize{9}{10}`; la jerarquía se da solo por negrita (título y etiquetas bold; sublíneas y valores regular). Columnas: logos 2.2 cm (img 2.0×2.2), X central, etiquetas `m{2.1cm}`, **valores `m{4.5cm}`** (ancho necesario para que el código `I24.104-PP30-PP01-P-DOCS-18X`, 28 car., quepa en una sola línea a 9pt — el usuario lo pidió explícitamente; NUNCA debe envolver); arraystretch 0.90, tabcolsep 2pt. Historial: se pidió primero 11pt, luego 9pt, y finalmente código en una línea (valores 3.1→4.5 cm; la columna central X absorbe la diferencia y las sublíneas siguen en 2 líneas sin traslapes). Lección: interlineado ≈ tamaño+1pt + arraystretch 0.90 hace que una celda de 2 líneas ≈ 2 filas de multirow. babel-spanish pone `\uchyph=0`: los textos en MAYÚSCULAS NO se hyphenan, los wraps son solo en espacios/guiones. Propagado a las 9 copias de `header.tex` (idénticas por md5) y recompilados los 8 PDF (0 refs indefinidas, 0 overfull vbox, mismas páginas).
- **Firmas de informes**: ELABORÓ J.ARBOLEDA, REVISÓ F.NAVIA, APROBÓ H.ROSERO. Fechas [DD/MM/AAAA] pendientes del usuario. logo1 = DML, logo2 = Smurfit (verificar tras copiar plantilla: una vez logo2 quedó duplicado con el logo DML).
- **Plantilla LaTeX**: NO editar `main.tex`, `preamble.tex`, `header.tex` (regla de la plantilla); solo `datos_proyecto.tex`, `sections/`, `references/`, `assets/`.
- **Portada y hoja de firmas (instrucción del usuario, 2026-09-03)**: son las ÚNICAS dos páginas del informe cuyas tablas llevan rejilla completa (todas las líneas verticales y horizontales, `{|...|}` + `\hline` por fila + `\rowcolor{green!15}` en encabezados). El resto del informe sigue en formato Elsevier (booktabs, sin bordes verticales). **Aplicado en los 8 informes + `Plantilla latex/` (2026-09-04)**: los archivos `00_portada.tex` (3 tablas) y `00_hojafirmas.tex` (2 tablas) están 100 % parametrizados con macros de `datos_proyecto.tex` → las 8 copias son idénticas (md5 único) y se propagan por copia desde SIM-002.
- **Convención de nombres (2026-09-03)**: carpetas de simulación con prefijo `1.0`–`8.0` en orden SIM; archivos de entrada CAESAR = `P2603-PR-SIM-XXX.C2` (sin "-PL"; 003/007 ya normalizados con "SIM"; SIM-010 no tiene .C2). Los .md/.tif/.wrn conservan el nombre viejo `P2603-PR-PL-...` por decisión del usuario (solo se renombraron .C2) — el regex del parser sigue siendo el de siempre.
- **Reorganización 2026-09-11 (vigente)**: carpetas de línea con prefijo de **dos dígitos** `01.0`–`13.0` (el de un dígito desordenaba: 1.0, 10.0, 11.0, 2.0…); `fix_pcf.py` vive en `scripts/`, el logo fuente en `assets/logo1.png`. Los scripts usan globs de un nivel (`*/P2603-PR-*.md`, `*/Graficas`) agnósticos al prefijo — **no crear una carpeta padre `lineas/`** (rompería los globs). Scratch CAESAR (CONTROLU/OCONTROLU/DBGENBIN/COMNDINP/TEMPMAT*/`*.c2db`/`*.XML`) queda en disco pero fuera de git (`.gitignore`); CAESAR lo regenera junto al .C2.
- **Triggers del workflow agnósticos al nombre de carpeta (2026-09-11)**: `.github/workflows/update-dashboard.yml` usa `'**/P2603-PR-*.md'` + `'**/Graficas/**'`. Lección: los patrones con nombre de carpeta literal quedan obsoletos silenciosamente tras un renombrado → usar siempre patrones por nombre de archivo.

## Errores resueltos (no repetir)

### Parser CAESAR II (2026-07-17)
- Los .md de CAESAR mezclan `\r\r\n` (miles de CR sueltos) → SIEMPRE normalizar saltos (`newline=''` + reemplazo explícito) antes de parsear.
- Regex vigentes: job `P2603-PR-PL-(?:SIM-)?\d+`, ratio `Ratio\s*\(%\):` (CAESAR pone espacio), caso `CASE \d+ \(([\w-]+)\)` (acepta "Alt-SUS").
- Compliance usa el ÚLTIMO CODE COMPLIANCE (resumen global), nunca valores parciales por caso.
- Verificación obligatoria tras regenerar JSON: comparar ratio/nodo contra [[20-Lineas/Resumen de líneas|la tabla verdad]].

### GitHub Pages (2026-07-17)
- Repo debe ser público (cuenta Free). Pages Source = "GitHub Actions" (no "Deploy from a branch": eso publica la raíz con Jekyll y excluye `_data/`).
- Todo job con `permissions` propios debe incluir `contents: read` si usa `actions/checkout`.

### SIM-012 (2026-09-02)
- Los `.tif` RGBA de CAESAR no los muestra el navegador → convertir a PNG con PIL.
- `compilar_informe.ps1` NO ejecuta bibtex → secuencia manual pdflatex→bibtex→pdflatex×2 (bibtex desde la raíz del informe, NO desde `build/`).
- B31.3: SL en 302.3.5 (no 304.3.5 — error corregido en generadorinf v1.0).

### Material TP304 residual en modelos CAESAR (2026-09-10)
- Síntoma: tras la recorrida "TP304L", SIM-007 y SIM-011 seguían con elementos en TP304. Detección robusta sin abrir el .C2: contar `137895.1` en el .md y, sobre todo, **comparar el admisible EXP contra el techo TP304L**: SA máx = 1.25×(115142.4+115142.4) = 287856 kPa; cualquier admisible EXP mayor (SIM-007: 325881.3; SIM-011: 314324.3/318970.1) solo se explica con Sc=Sh=137895.1 (20 ksi). Con SL del propio reporte se recalcula el ratio real: SA(TP304L) = 287856 − SL.
- Al corregir el material, los ESFUERZOS pueden cambiar (SIM-007: 279.6→191.8 MPa; el material trae E y propiedades) → las gráficas de la corrida vieja quedan obsoletas. En SIM-011 solo cambió el admisible (esfuerzos idénticos) → sus tifs siguieron válidos. Regla: tras una recorrida, comparar Code stresses antes de reusar gráficas.
- CAESAR no siempre guarda el cambio de material en la primera recorrida: la del 13:58 de SIM-007 salió idéntica a la anterior; la del 14:42 (con el .C2 modificado, 61 523 vs 61 168 bytes) sí reflejó el cambio.

### Informes: tablas largas de esfuerzos (2026-09-10)
- `extraer_informe.py` emite `tab_esfuerzos_critico.tex` como float `table`; con >~50 filas desborda la página ("Float too large"). Se convirtió a mano a `longtable` en SIM-010 (178 filas), SIM-011 (156), SIM-012 (58) y SIM-015 (136). **La conversión se pierde al re-ejecutar el script** → pendiente emitir longtable automático.
- Esquema de assets de gráficas CAESAR (2026-09-10): `graf_desplazamiento[_N].png` → §9.1, `graf_stress_percent[_N].png` → §9.2, `graf_nodos_soporte[_N].png` → §9.3 (sufijo `_N` solo si hay más de una vista). Los `.tex` de los 11 informes ya usan este esquema; los assets viejos (`NodosSoporte.png`, `Dezplazamiento.png`, `ResultadosGraficos*`) quedaron sin referencia.
- El warning `\Bbbk already defined` (MiKTeX + plantilla) es benigno y aparece en todos los informes; no es falla de compilación.

### PCF corrupto de Plant 3D: coordenada centinela y duplicación 58× (2026-09-22, PCF120)
- Plant 3D vuelca los componentes sin geometría resuelta en la coordenada centinela **(-9776646, -9840066, -102887) con bore 0.0000**, como PRIMER bloque de cada sección `PIPELINE-REFERENCE`. En PCF120: 57 bloques (24 FLANGE LJ, 11 VALVE, 18 SUPPORT, 2 OLET, 2 ELBOW 45 SW). No es defecto de `fix_pcf.py` (ya venía en el original).
- El mismo defecto **duplica gaskets/pernos/welds en TODAS las secciones** (PCF120: 1336 gaskets → 25 únicos, 1162 pernos → 22, 148 welds → 91; factor ≈58 = n.º de secciones). CAESAR los ignora, pero la duplicación invalida cualquier heurística de "hardware vecino" para ubicar componentes. PCF118 sano no la tiene (45/45).
- **Rescate determinista**: los stub-ends quedan en coordenadas reales aunque sus bridas se pierdan → emparejarlos (colineales, enfrentados, mismo bore) reconstruye cada unión: FF = gap − 2×3.175 mm; el FF identifica el tipo de válvula (knife 3"=50.96, check 3"=73.0, butterfly 3"≈42-47, mag meter 4"=248). El bore se toma del tubo vecino en el nodo compartido.
- `fix_pcf.py` degrada los stub-ends sin pareja a PIPE **sin SKEY**: al fusionarlos a FLANGE hay que reponer `SKEY FLWN` explícitamente.
- **PCF: `CENTRE-POINT` de un ELBOW es la intersección de las tangentes**, no el centro del arco (verificado con un ELL 90 SW real). Plant 3D puede dejar `ANGLE` corrupto en bloques basura (9000 en unos ELL 45 → corregir a 4500).
- Script: `scripts/fix_pcf120_basura.py` (`--proponer`/`--aplicar`/`--verificar`). Reusable si otro PCF llega con el mismo defecto.

### PCF-301 / práctica de diagnóstico previo (2026-10-05)

- **Antes de `fix_pcf.py`, diagnóstico read-only**: `fix_pcf.py` NO tiene modo prueba y escribe el respaldo `... - ORIGINAL PLANT3D.pcf` con `shutil.copyfile` → **re-ejecutarlo sobre un PCF ya corregido sobrescribe el original con la versión corregida**. Verificar siempre que el respaldo no exista antes de correrlo. Chequeos útiles (5 min): coordenadas > 1e6 mm (centinela), duplicados de GASKET/BOLT/WELD, bore 0, extremos sueltos vs END-POSITION-NULL (contar bridas de longitud cero y gaskets como componentes para no generar falsos sueltos), descripciones de material, PIPING-SPEC por componente, SKEY de soportes.
- **Soportes de Plant 3D**: en PCF-301, 7 de 13 llegan con SKEY `ANCH` (anclaje) — no verificado si es el valor por defecto del catálogo → al importar en CAESAR pueden quedar como anclajes totales y sobre-restringir (resultados EXP irreales). Decisión del usuario: él reclasifica en CAESAR y reporta al equipo de tubería — el agente no modifica soportes en el PCF salvo instrucción.
- **Bridas LJ A182 F304 (sin L)** en spec `SSS3`: ya van 2 líneas (PCF120, PCF-301) → patrón del catálogo de Plant 3D, no error puntual; reportar a tubería en bloque.

### Alcance de análisis: Carpeta 13.0 — Succión bomba PP30BT17 (2026-10-05)

- **Suspensión / revisión por costo-beneficio**: se suspende el modelado en CAESAR por tratarse de un tramo muy corto cuyo costo analítico es desproporcionado respecto a la criticidad del trazado. Queda registrado como «En revisión / Suspendido» en tabla verdad y pendientes; no se le asigna código SIM por ahora.

### .md CAESAR con layout EXTENDED (2026-10-10, SIM-023)
- El .md de SIM-023 no trae `B31.3 STRESSES REPORT` ni `RESTRAINTS REPORT` planos: usa `STRESSES EXTENDED (LEGACY) REPORT` (13 columnas: Node, Axial, Bending, Torsion, Hoop, Max Intensity, SIFi, SIFo, Code, Allowable, Ratio, Piping Code, Element) y `RESTRAINTS EXTENDED REPORT` (Node, FX, FY, FZ, Resultante, MX, MY, MZ, Resultante, Type/Tag). Además los títulos llevan paréntesis → el regex de secciones `[A-Z0-9. ]+` no los capturaba (StopIteration al buscar el caso crítico).
- `extraer_informe.py` adaptado con fallback: regex de títulos acepta `()`; esfuerzos prefieren `B31.3 STRESSES` y caen a EXTENDED con su mapa de columnas (bending=f[2], code=f[8], allow=f[9], ratio=f[10]); restricciones igual (fx..fz=f[1..3], mx..mz=f[5..7]). Compatible hacia atrás: verificado que los .md viejos no traen secciones EXTENDED.

### Exportación multi-hoja de Plant 3D: PCF122 y 5000.pcf (2026-10-14, carpeta 21)
- **Defecto de origen**: Al exportar líneas en múltiples hojas isométricas (-1..-N), Plant 3D genera spools de continuación duplicados en las fronteras de corte marcados con `CONTINUATION`, e inserta bloques `END-POSITION-NULL` y `END-CONNECTION-PIPELINE` con referencias vacías. Además, múltiples `PIPELINE-REFERENCE` en un mismo archivo confunden el traductor de CAESAR II 2019 arrojando `RERR "DATE-DMY" is an unknown keyword`.
- **Desconexión de ramales por TAP-CONNECTION**: Plant 3D inserta `TAP-CONNECTION` y `CO-ORDS` dentro del bloque `PIPE` cabezal sin generar nodos de corte; CAESAR II no parte tubos por coordenadas de tap y deja los ramales desconectados (flotando).
- **Desconexión de drenajes por stub weld**: En injertos directos a tubos grandes (10" a drenaje 4"), la válvula se ubica en el radio exterior del cabezal dejando un hueco de ~76.7 mm sin elemento que la una al eje del cabezal.
- **Protocolo de solución**:
  1. Consolidar todas las hojas en un solo `PIPELINE-REFERENCE` al inicio del archivo.
  2. Eliminar `END-POSITION-NULL`, `END-CONNECTION-PIPELINE` y banderas `CONTINUATION`.
  3. Deduplicar por clave `(tipo, coordenadas_ordenadas)`.
  4. Partir explícitamente el tubo cabezal en los puntos de intersección de ramales y soportes con peso proporcional.
  5. Insertar tramo de tubería niple/stub que conecte el eje del cabezal con el inicio de la válvula de drenaje.
  6. Validar mediante grafo: `grupos_conexos == 1`, 0 duplicados, 0 solapes y extremos libres idénticos a los terminales físicos.
  - Scripts de referencia: `scripts/fix_pcf122_dedupe.py` y `scripts/fix_5000_pcf.py`.

## Estilo de entregables (de `AGENTS.md`)

- Prohibido viñetas en informes cliente; tablas Elsevier (`toprule/midrule/bottomrule`, sin bordes verticales, leyenda arriba).
- Figuras con leyenda debajo, citadas antes de aparecer; ecuaciones numeradas con variables definidas después.
- `siunitx` con espacio valor-unidad (`25 °C`); voz impersonal; trazabilidad de todo número al `.md`.


## Paquete D. Gómez — CAESAR II v15 (2026-11-30)

- **Adaptador separado** `scripts/extraer_informe_v15.py` (no se tocó `extraer_informe.py`): el .OUT v15 no trae CODE COMPLIANCE global, reporta por caso (HYD/SUS/EXP) en N/mm2 y SÍ trae input echo (T1/P1/PHyd/material/CA/soportes/rígidos). Caso gobernante = máximo ratio entre casos evaluados.
- **Bases de diseño por línea desde el modelo**, no las congeladas DML (las de D. Gómez son 6 bar / 9 bar hidro / CA 1 mm / 969 kg/m³ / B31.3-2022).
- **Imágenes de Word**: se extraen en orden de documento (`word/media` vía rels) y se contrastan contra el .OUT antes de usarlas. Mapas «Code Stress by Percent» sin caso o que no coinciden con el gobernante → vistas del modelo; imágenes de otra revisión → excluidas. Bloques rojos = símbolo de anclaje.
- **Lección**: editar .tex con Write/Edit, nunca con python/heredoc desde la terminal: la terminal colapsa las barras invertidas (`\textdegree` quedó como TAB + "extdegree"). Verificar con `grep -nP "[\x00-\x08\x0B\x0C\x0E-\x1F]" sections/*.tex`.
- **Lección**: babel-spanish pone coma decimal dentro de `\num` → `\decimalpoint` al inicio de `01_frontmatter.tex`.
- Fecha de corrida posterior a la de emisión (PCF 307): se omite del texto; el usuario pidió incluir la línea con las fechas dadas.

## Portal web con las 30 líneas y correos de autor (2026-11-30)

- **Correos de autor correspondiente** (dados por el usuario): J. Arboleda `proyectos2@dmlsas.com`, D. Gómez `david.gomez@dmlsas.com`. Distintos del correo del pie de página (`administrativo@dmlsas.com.co`, membrete). La etiqueta inglesa de elsarticle «Email address» se traduce con etoolbox `patchcmd` sobre `printFirstPageNotes`, al final de `config/preamble.tex`.
- **Líneas D. Gómez en Inicio/Técnico**: la carpeta 22 (CAESAR v15) no está en git, así que el workflow no puede parsearla. Solución: `scripts/generar_lineas_dg.py` genera `dashboard/_data/lineas_dgomez.json` (versionado) y `parse_caesar_md.py::merge_paquetes()` lo fusiona en `lineas.json` en cada corrida del workflow. Cada línea lleva `elaboro`, `transmittal`, `codigo_doc` e `informe_pdf` (tomados de transmittal.json).
- **Lección**: no regenerar `lineas.json` localmente con el parser completo, porque hay .md locales no versionados (SIM-022, carpeta 21) que el workflow no ve. Se fusiona sobre el JSON actual.
- **Lección**: las imágenes con carga diferida del Inicio se creaban después del `initLazyLoading` de images.js. Ahora se llama de nuevo tras cada render.
