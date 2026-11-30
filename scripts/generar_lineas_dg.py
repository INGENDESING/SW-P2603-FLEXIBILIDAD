"""Genera dashboard/_data/lineas_dgomez.json con las 16 líneas del paquete D. Gómez
(carpeta 22, CAESAR II v15) en el mismo esquema de lineas.json, para que Inicio,
Técnico y la ficha de línea del dashboard las muestren junto a las de J. Arboleda.

Fuente: los .OUT de la carpeta 22 (vía scripts/extraer_informe_v15.extract) y los
metadatos de `informes D.Gomez/<ID>/config/datos_proyecto.tex`. Las imágenes se copian a
dashboard/assets/iso/ (vista del modelo) y dashboard/assets/graficos/ (figuras de
desplazamientos y esfuerzos generadas desde el .OUT).

La carpeta 22 no está en git; por eso el JSON se genera localmente y se versiona, y
scripts/parse_caesar_md.py lo fusiona en lineas.json en cada ejecución del workflow.

Unidades: el .OUT está en N/mm2 (= MPa); lineas.json usa kPa para esfuerzos
(1 MPa = 1000 kPa), mm para desplazamientos, N y N·m para cargas.

Uso:  python scripts/generar_lineas_dg.py
"""
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extraer_informe_v15 import SRC, OUT_BASE, extract  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DASH = ROOT / 'dashboard'
OUT_JSON = DASH / '_data' / 'lineas_dgomez.json'
FECHA_ANALISIS = '2026-11-05'   # fecha de elaboración del paquete (aprobada por el usuario)


def macros(tex: Path) -> dict:
    return {m.group(1): m.group(2) for m in re.finditer(
        r'\\newcommand\{\\(\w+)\}\{(.*)\}\s*$', tex.read_text(encoding='utf-8'), re.M)}


def imagen_modelo(ident: str):
    """Elige la vista del modelo para la tarjeta: Plant 3D primero, luego el modelo de
    análisis, descartando las marcadas como incoherentes con el .OUT."""
    md = OUT_BASE / '_imagenes' / ident / 'analisis.md'
    filas = []
    for ln in md.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^\|\s*\**img(\d+)\**\s*\|([^|]*)\|([^|]*)\|([^|]*)\|', ln)
        if m:
            filas.append((int(m.group(1)), m.group(2).lower(), m.group(4).strip().lower()))
    plant = [n for n, t, c in filas if 'plant 3d' in t or '3d de planta' in t]
    modelo = [n for n, t, c in filas if t.strip().startswith('modelo') and not c.startswith('**no')]
    sel = (plant or modelo or [None])[0]
    return f'img_{sel}.png' if sel else None


def kpa(x):
    return round(x * 1000.0, 1) if x is not None else None


def linea(carpeta: str, transm: dict) -> dict:
    ident = carpeta.replace(' ', '-')
    outs = sorted((SRC / carpeta / carpeta).glob('*.OUT'))
    if len(outs) != 1:
        sys.exit(f'ERROR: {carpeta}: se esperaba un .OUT, hay {len(outs)}')
    d = extract(outs[0])
    A = OUT_BASE / ident / 'assets'
    mac = macros(OUT_BASE / ident / 'config' / 'datos_proyecto.tex')
    g = d['gob']
    lbl = d['lbl']

    # Isométrico / vista del modelo y figuras de resultados
    iso_name = imagen_modelo(ident)
    iso = None
    if iso_name and (A / iso_name).exists():
        dst = DASH / 'assets' / 'iso' / f'DG-{ident}.png'
        shutil.copy2(A / iso_name, dst)
        iso = f'assets/iso/{dst.name}'
    graf = []
    for i, f in enumerate(('fig_esfuerzos.png', 'fig_desplazamientos.png'), 1):
        if (A / f).exists():
            dst = DASH / 'assets' / 'graficos' / f'DG-{ident}-{i}.png'
            shutil.copy2(A / f, dst)
            graf.append(f'assets/graficos/{dst.name}')

    # Desplazamientos: caso de operación (W+T1+P1) y rango térmico, si existen
    def caso_tipo(n):
        return lbl.get(n, str(n))
    displ = {}
    for key, cond in (('ope', lambda c: c['tipo'] == 'OPE' and c['comb'] == 'W+T1+P1'),
                      ('termico', lambda c: c['comb'].replace(' ', '').endswith('=L2-L3'))):
        n = next((c['n'] for c in d['casos'] if cond(c) and c['n'] in d['displ']), None)
        if n is None:
            continue
        rows = d['displ'][n]
        displ[key] = {'caso': caso_tipo(n),
                      'nodes': [{'node': r['node'], 'dx': r['dx'], 'dy': r['dy'], 'dz': r['dz']} for r in rows],
                      'max_dx': max(abs(r['dx']) for r in rows), 'max_dy': max(abs(r['dy']) for r in rows),
                      'max_dz': max(abs(r['dz']) for r in rows)}

    # Restricciones: envolvente máxima/mínima de operación y prueba hidrostática
    restr, total = {}, 0
    orden = sorted(d['restr'], key=lambda n: (0 if n == 8 else 1 if n == 9 else 2, n))
    for n in orden:
        c = next((c for c in d['casos'] if c['n'] == n), {'tipo': '', 'comb': ''})
        key = {8: 'ope_max', 9: 'ope_min'}.get(n, c['tipo'].lower() or f'c{n}')
        nota = {8: ' (envolvente máxima)', 9: ' (envolvente mínima)'}.get(n, '')
        restr[key] = {'caso': caso_tipo(n) + nota, 'nodes': d['restr'][n]}
        total = max(total, len(d['restr'][n]))

    # Esfuerzos: filas del caso gobernante (kPa)
    filas = [{'node': r['node'], 'slp': kpa(r['slp']), 'fa': kpa(r['fa']), 'bending': kpa(r['bending']),
              'torsion': kpa(r['torsion']), 'code': kpa(r['code']), 'allowable': kpa(r['allow']),
              'ratio': r['ratio']} for r in g['rows']]
    smax = max((e for e in d['evals']), key=lambda e: e['code'])

    doc = transm.get(carpeta, {})
    return {
        'id': ident,
        'job_name': d['job'],
        'nombre': f'Línea {carpeta}',
        'carpeta': '22 ANALISIS FLEXIBILIDAD INGENIERO DAVID GOMEZ',
        'elaboro': mac.get('firmaElaboro', 'D.GOMEZ'),
        'transmittal': 'TR-002',
        'codigo_doc': mac.get('docCodigo') or doc.get('codigo'),
        'informe_pdf': doc.get('pdf'),
        'software': f"CAESAR II {d['version']}".strip(),
        'norma': d['codigo'],
        'isometrico': iso,
        'reporte_md': None,
        'resultados_graficos': graf,
        'fecha_analisis': FECHA_ANALISIS,
        'compliance': {
            'passed': all(e['passed'] for e in d['evals']) if all(
                isinstance(e['passed'], bool) for e in d['evals']) else None,
            'max_ratio_pct': g['ratio'], 'max_node': g['node'],
            'loadcase': f"{g['n']} ({g['tipo']}) {g['comb']}",
            'code_stress_kpa': kpa(g['code']), 'allowable_kpa': kpa(g['allow']),
            'casos_evaluados': [{'caso': f"{e['n']} ({e['tipo']}) {e['comb']}", 'passed': e['passed'],
                                 'ratio_pct': e['ratio'], 'node': e['node'],
                                 'code_kpa': kpa(e['code']), 'allowable_kpa': kpa(e['allow'])}
                                for e in sorted(d['evals'], key=lambda e: e['n'])],
            'elements': [],
        },
        'displacements': {'load_cases': displ},
        'restraints': {'load_cases': restr, 'total_restraints': total},
        'stresses': {'max_stress': kpa(smax['code']), 'max_node': smax['node'],
                     'max_case': f"{smax['n']} ({smax['tipo']}) {smax['comb']}",
                     'caso_tabla': f"{g['n']} ({g['tipo']}) {g['comb']}", 'rows': filas},
    }


def main():
    tj = DASH / '_data' / 'transmittal.json'
    transm = {}
    if tj.exists():
        for grp in json.loads(tj.read_text(encoding='utf-8'))['grupos']:
            for doc in grp['documentos']:
                transm[doc['linea']] = doc
    carpetas = sorted(p.name for p in SRC.iterdir() if p.is_dir())
    lineas = [linea(c, transm) for c in carpetas]
    OUT_JSON.write_text(json.dumps({'lineas': lineas}, indent=1, ensure_ascii=False), encoding='utf-8')
    for l in lineas:
        c = l['compliance']
        print(f"{l['id']:8s} {l['codigo_doc']} {c['max_ratio_pct']:5.1f} % @{c['max_node']} {c['loadcase']}"
              f" | iso={l['isometrico']} graf={len(l['resultados_graficos'])}"
              f" displ={list(l['displacements']['load_cases'])} restr={list(l['restraints']['load_cases'])}")
    print(f'{len(lineas)} líneas -> {OUT_JSON.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
