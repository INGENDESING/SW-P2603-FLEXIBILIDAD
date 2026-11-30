"""Extracción de tablas y figuras para informes LaTeX desde reportes .OUT de
CAESAR II v15 (B31.3-2022, unidades SI-Bar: N/mm2, N, N.m, mm).

Adaptador del pipeline `generadorinf.md` v1.1 para la carpeta 22 (análisis del
Ing. D. Gómez). NO reemplaza a `extraer_informe.py` (formato CAESAR II 2019).

Diferencias de formato que maneja:
  * No hay CODE COMPLIANCE global: un `B31.3-2022 STRESSES REPORT` por caso
    evaluado (HYD/SUS/EXP) con su línea `Stresses Evaluation CHECK PASSED/FAILED`.
    Caso gobernante = mayor ratio entre los casos evaluados.
  * El .OUT trae input echo: geometría, T1/P1/PHyd, material, admisibles,
    restricciones, rígidos (válvulas/bridas), SIF & TEES.
  * Filas tab-separadas; esfuerzos en N/mm2 (= MPa).

Uso:
  python scripts/extraer_informe_v15.py --carpeta "PCF 306" --id PCF-306
  python scripts/extraer_informe_v15.py --todas
Salida: informes D.Gomez/<ID>/assets/ (tab_*.tex, fig_*.png, img_N.png,
resumen_extraccion.json).
"""
import argparse
import json
import math
import re
import shutil
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / '22 ANALISIS FLEXIBILIDAD IN GENIERO DAVID GOMEZ'
OUT_BASE = ROOT / 'informes D.Gomez'

# Diámetro exterior (mm) → NPS (ASME B36.10M / B36.19M)
NPS = {21.336: '1/2', 26.670: '3/4', 33.401: '1', 48.260: '1 1/2', 60.325: '2',
       73.025: '2 1/2', 88.900: '3', 114.300: '4', 168.275: '6', 219.075: '8',
       273.050: '10', 323.850: '12', 355.600: '14', 406.400: '16', 457.200: '18',
       508.000: '20', 609.600: '24'}

REPORT_RE = re.compile(r'^(B31\.3-\d+ STRESSES|DISPLACEMENTS|RESTRAINTS) REPORT')
CASE_RE = re.compile(r'^CASE (\d+) \(([\w-]+)\) (.+?)\s*$')
END_RE = re.compile(r'^\s*(COORDINATE REPORT|PROJECT:|CAESAR II v\.|\s*Jobname:)', re.I)
LONG_ROWS = 40
# Materiales genéricos de la base de datos de CAESAR II → rótulo en español
MAT_ES = {'LOW CARBON STEEL': 'Acero de bajo carbono (genérico)'}


# ---------------------------------------------------------------- utilidades

def read_out(path: Path) -> list:
    raw = path.read_bytes().decode('latin-1')
    return raw.replace('\r\n', '\n').replace('\r', '\n').split('\n')


def fnum(s):
    s = (s or '').strip().replace(',', '')
    if not s or s in ('N/A', '-'):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def tab_rows(lines, nmin):
    rows = []
    for ln in lines:
        if re.match(r'^\s*\d+\t', ln):
            f = [x.strip() for x in ln.split('\t')]
            if len(f) >= nmin and f[0].isdigit():
                rows.append(f)
    return rows


def num(x, dec=1):
    if x is None:
        return '--'
    return r'\num{' + f'{x:.{dec}f}' + '}'


def esc(s):
    return (s.replace('\\', r'\textbackslash{}').replace('%', r'\%')
            .replace('&', r'\&').replace('_', r'\_').replace('#', r'\#'))


def table(label, caption, cols, header, body, size=r'\small', long=None):
    """Tabla Elsevier (booktabs). long=True → longtable con encabezado repetido."""
    if long is None:
        long = len(body) > LONG_ROWS
    hdr = ' & '.join(header) + r' \\'
    if long:
        n = len(header)
        out = ['{' + size, f'\\begin{{longtable}}{{{cols}}}',
               f'  \\caption{{{caption}}}\\label{{{label}}} \\\\',
               r'  \toprule', '  ' + hdr, r'  \midrule', r'  \endfirsthead',
               f'  \\multicolumn{{{n}}}{{l}}{{\\small\\itshape Continuación de la Tabla~\\ref{{{label}}}}} \\\\',
               r'  \toprule', '  ' + hdr, r'  \midrule', r'  \endhead',
               r'  \bottomrule', r'  \endlastfoot']
        out += ['  ' + ' & '.join(r) + r' \\' for r in body]
        out += [r'\end{longtable}', '}', '']
        return '\n'.join(out)
    out = [r'\begin{table}[htbp]', r'  \centering', f'  {size}',
           f'  \\caption{{{caption}}}', f'  \\label{{{label}}}',
           f'  \\begin{{tabular}}{{{cols}}}', r'    \toprule', '    ' + hdr,
           r'    \midrule']
    out += ['    ' + ' & '.join(r) + r' \\' for r in body]
    out += [r'    \bottomrule', r'  \end{tabular}', r'\end{table}', '']
    return '\n'.join(out)


# ---------------------------------------------------------------- extracción

def split_sections(lines):
    secs, cur = [], None
    for i, ln in enumerate(lines):
        m = REPORT_RE.match(ln)
        if m:
            cur = {'report': m.group(1).split()[-1] if 'STRESSES' in m.group(1)
                   else m.group(1), 'case': None, 'lines': []}
            if 'STRESSES' in m.group(1):
                cur['report'] = 'STRESSES'
            secs.append(cur)
            for nxt in lines[i + 1:i + 4]:
                c = CASE_RE.match(nxt)
                if c:
                    cur['case'] = (int(c.group(1)), c.group(2), c.group(3))
                    break
            continue
        if cur is not None:
            if END_RE.match(ln):
                cur = None
            else:
                cur['lines'].append(ln)
    return secs


def parse_echo(lines):
    """Primer input echo: desde el primer 'PIPE DATA' hasta 'INPUT UNITS USED'."""
    try:
        i0 = next(i for i, l in enumerate(lines) if l.strip() == 'PIPE DATA')
    except StopIteration:
        return {}
    i1 = next((i for i in range(i0, len(lines)) if 'INPUT UNITS USED' in lines[i]),
              len(lines))
    echo = lines[i0:i1]
    long_m, n_elem = 0.0, 0
    dims, temps, presiones, phyd, mats, fluid, cor = {}, set(), set(), set(), set(), set(), set()
    rigids, sifs, restr = [], {}, []
    bends = reducers = 0
    sc = sh = sy = None
    cur_dia = None
    for ln in echo:
        m = re.match(r'^\s*From\s+(\d+)\s+To\s+(\d+)(.*)$', ln)
        if m:
            n_elem += 1
            d = [float(v) for v in re.findall(r'D[XYZ]=\s*(-?[\d.]+)\s*m', m.group(3))]
            long_m += math.sqrt(sum(v * v for v in d))
            continue
        m = re.search(r'Dia=\s*([\d.]+)\s*mm\s+Wall=\s*([\d.]+)\s*mm(?:\s+Cor=\s*([\d.]+))?', ln)
        if m:
            cur_dia = (float(m.group(1)), float(m.group(2)))
            dims[cur_dia] = dims.get(cur_dia, 0) + 1
            if m.group(3):
                cor.add(float(m.group(3)))
        for rx, dest in ((r'T1=\s*(-?[\d.]+)\s*C', temps), (r'P1=\s*([\d.]+)\s*bar', presiones),
                         (r'PHyd=\s*([\d.]+)\s*bar', phyd), (r'Fluid Den=\s*([\d.]+)', fluid)):
            mm = re.search(rx, ln)
            if mm:
                dest.add(float(mm.group(1)))
        mm = re.search(r'Mat=\s*\((\d+)\)(.+?)(?:\s{2,}|$)', ln)
        if mm:
            mats.add(f'({mm.group(1)}) {mm.group(2).strip()}')
        if re.match(r'^\s*BEND at', ln):
            bends += 1
        if ln.strip() == 'REDUCER':
            reducers += 1
        mm = re.match(r'^\s*RIGID\s+Weight=\s*([\d.,]+)\s*N\s+Type=(.+?)\s*$', ln)
        if mm:
            rigids.append({'peso_N': fnum(mm.group(1)), 'tipo': mm.group(2).strip()})
        mm = re.match(r'^\s*Node\s+(\d+)\s+(Welding Tee|Weldolet|Sweepolet|Reinforced|Unreinforced'
                      r'|Extruded|Sockolet|Butt Weld|Double Welded|Fillet|Socket)', ln)
        if mm:
            sifs[int(mm.group(1))] = mm.group(2)
        mm = re.match(r'^\s*Node\s+(\d+)\s+(ANC|[+-]?[XYZ]|Guide|LIM|R[XYZ])\b(.*)$', ln)
        if mm:
            resto = mm.group(3)
            gap = re.search(r'Gap=\s*([\d.]+)\s*mm', resto)
            mu = re.search(r'Mu\s*=\s*([\d.]+)', resto)
            restr.append({'node': int(mm.group(1)), 'tipo': mm.group(2),
                          'gap_mm': float(gap.group(1)) if gap else None,
                          'mu': float(mu.group(1)) if mu else None})
        if sc is None:
            mm = re.search(r'Sc=\s*([\d.]+)\s*N/mm2\s+Sh1=\s*([\d.]+)', ln)
            if mm:
                sc, sh = float(mm.group(1)), float(mm.group(2))
        if sy is None:
            mm = re.search(r'Sy=\s*([\d.]+)\s*N/mm2', ln)
            if mm:
                sy = float(mm.group(1))
    amb = None
    for ln in lines:
        mm = re.search(r'DEFAULT AMBIENT TEMPERATURE=\s*([\d.]+)', ln)
        if mm:
            amb = float(mm.group(1))
            break
    # dedupe restricciones (cada una aparece una vez en la 1.ª forma)
    seen, rr = set(), []
    for r in restr:
        k = (r['node'], r['tipo'])
        if k not in seen:
            seen.add(k)
            rr.append(r)
    return {
        'longitud_m': round(long_m, 2), 'n_elementos': n_elem,
        'dimensiones': [{'od_mm': od, 'pared_mm': w, 'nps': NPS.get(round(od, 3)),
                         'n_bloques': n} for (od, w), n in sorted(dims.items(), key=lambda x: -x[0][0])],
        'T1_C': sorted(temps), 'P1_bar': sorted(presiones), 'PHyd_bar': sorted(phyd),
        'materiales': sorted(mats), 'densidad_fluido_kgm3': sorted(fluid),
        'corrosion_mm': sorted(cor), 'Sc_MPa': sc, 'Sh_MPa': sh, 'Sy_MPa': sy,
        'T_ambiente_C': amb, 'codos': bends, 'reductores': reducers,
        'rigidos': rigids, 'sif_tees': [{'node': k, 'tipo': v} for k, v in sorted(sifs.items())],
        'restricciones_input': sorted(rr, key=lambda r: (r['node'], r['tipo'])),
    }


def extract(out_path: Path):
    lines = read_out(out_path)
    head = '\n'.join(lines[:5])
    job = re.search(r'Job Name:\s*(.+?)\s*$', head, re.M)
    ver = re.search(r'CAESAR II (v\.\S+)\s+(Ver\.\S+)\s+Date:\s*(.+?)\s+Time', head)
    code_ed = next((re.search(r'B31\.3\s*-?\s*(\d{4}),\s*(.+?)\s*$', l) for l in lines
                    if 'Piping Code' in l), None)
    casos = []
    try:
        i0 = next(i for i, l in enumerate(lines) if 'LISTING OF STATIC LOAD CASES' in l)
        for l in lines[i0 + 1:i0 + 40]:
            m = re.match(r'^\s*(\d+) \(([\w-]+)\) (.+?)\s*$', l)
            if m:
                casos.append({'n': int(m.group(1)), 'tipo': m.group(2), 'comb': m.group(3)})
            elif casos and 'TABLE OF CONTENTS' in l:
                break
    except StopIteration:
        pass
    secs = split_sections(lines)
    lbl = {c['n']: f"{c['n']} ({c['tipo']}) {c['comb']}" for c in casos}

    # ---- esfuerzos por caso evaluado ----
    evals = []
    for s in secs:
        if s['report'] != 'STRESSES' or not s['case']:
            continue
        txt = '\n'.join(s['lines'])
        verdict = re.search(r'Stresses Evaluation CHECK (PASSED|FAILED)', txt)
        r = re.search(r'Ratio \(%\):\s+([\d.]+)\s+@Node\s+(\d+)', txt)
        c = re.search(r'^Code:\s+([\d.]+)\s+Allowable:\s+([\d.]+)', txt, re.M)
        rows = []
        for f in tab_rows(s['lines'], 12):
            rows.append({'node': int(f[0]), 'slp': fnum(f[1]), 'fa': fnum(f[2]),
                         'bending': fnum(f[3]), 'torsion': fnum(f[4]),
                         'sif_i': fnum(f[5]), 'sif_o': fnum(f[6]),
                         'code': fnum(f[9]), 'allow': fnum(f[10]), 'ratio': fnum(f[11])})
        n, tipo, comb = s['case']
        if n not in lbl:
            lbl[n] = f'{n} ({tipo}) {comb}'
        evals.append({'n': n, 'tipo': tipo, 'comb': comb,
                      'passed': verdict.group(1) == 'PASSED' if verdict else None,
                      'ratio': float(r.group(1)), 'node': int(r.group(2)),
                      'code': float(c.group(1)), 'allow': float(c.group(2)),
                      'rows': [x for x in rows if x['ratio'] is not None],
                      'n_sin_admisible': sum(1 for x in rows if x['ratio'] is None and x['code'] is not None)})
    if not evals:
        sys.exit(f'ERROR: sin STRESSES REPORT en {out_path}')
    gob = max(evals, key=lambda e: e['ratio'])

    displ, restr = {}, {}
    for s in secs:
        if not s['case']:
            continue
        n = s['case'][0]
        if n not in lbl:
            lbl[n] = f'{n} ({s["case"][1]}) {s["case"][2]}'
        if s['report'] == 'DISPLACEMENTS':
            rows = [{'node': int(f[0]), 'dx': fnum(f[1]) or 0.0, 'dy': fnum(f[2]) or 0.0,
                     'dz': fnum(f[3]) or 0.0} for f in tab_rows(s['lines'], 4)
                    if not any('*' in v for v in f[1:4])]
            if rows:
                displ[n] = rows
        elif s['report'] == 'RESTRAINTS':
            rows = []
            for f in tab_rows(s['lines'], 7):
                t = re.search(r'TYPE=([^;]+);?', '\t'.join(f[7:]))
                rows.append({'node': int(f[0]), 'fx': fnum(f[1]) or 0.0, 'fy': fnum(f[2]) or 0.0,
                             'fz': fnum(f[3]) or 0.0, 'mx': fnum(f[4]) or 0.0,
                             'my': fnum(f[5]) or 0.0, 'mz': fnum(f[6]) or 0.0,
                             'type': t.group(1).strip() if t else ''})
            if rows:
                restr[n] = rows
    return {'out': out_path, 'job': job.group(1) if job else '',
            'version': f'{ver.group(1)} {ver.group(2)}' if ver else '',
            'fecha': ver.group(3).strip() if ver else '',
            'codigo': f'B31.3-{code_ed.group(1)} ({code_ed.group(2)})' if code_ed else '',
            'casos': casos, 'lbl': lbl, 'evals': evals, 'gob': gob,
            'displ': displ, 'restr': restr, 'echo': parse_echo(lines)}


# ---------------------------------------------------------------- salidas

def write_tables(d, A: Path, nombre: str):
    lbl, e = d['lbl'], d['echo']
    w = lambda fn, s: (A / fn).write_text(s, encoding='utf-8')

    w('tab_casos.tex', table('tab:casos', f'Casos de carga del análisis --- {nombre}.', 'cll',
                             ['Caso', 'Tipo', 'Combinación'],
                             [[str(c['n']), esc(c['tipo']), esc(c['comb'])] for c in d['casos']]))

    body = [[esc(lbl[v['n']]), 'Cumple' if v['passed'] else 'No cumple', f"{v['ratio']:.1f}",
             str(v['node']), num(v['code']), num(v['allow'])] for v in sorted(d['evals'], key=lambda v: v['n'])]
    w('tab_cumplimiento.tex', table(
        'tab:cumplimiento', f'Verificación de esfuerzos por caso evaluado según ASME B31.3 --- {nombre}.',
        'lcrrrr', ['Caso', 'Resultado', r'Ratio máx. (\%)', 'Nodo', r'Esfuerzo (\si{MPa})',
                   r'Admisible (\si{MPa})'], body))

    cond = [['Temperatura de operación $T_1$', ', '.join(f'{t:g}' for t in e['T1_C']) + r'~\si{\celsius}'],
            ['Temperatura ambiente (instalación)', (f"{e['T_ambiente_C']:.1f}" if e['T_ambiente_C'] else '--') + r'~\si{\celsius}'],
            ['Presión de operación $P_1$', ', '.join(f'{p:g}' for p in e['P1_bar']) + r'~\si{bar}'],
            ['Presión de prueba hidrostática $P_{hid}$', (', '.join(f'{p:g}' for p in e['PHyd_bar']) + r'~\si{bar}') if e['PHyd_bar'] else 'No definida'],
            ['Material', esc('; '.join(MAT_ES.get(m.split(') ', 1)[-1], m.split(') ', 1)[-1])
                                       for m in e['materiales']))],
            ['Densidad del fluido', ', '.join(f'{x:g}' for x in e['densidad_fluido_kgm3']) + r'~\si{kg/m^3}'],
            ['Sobreespesor de corrosión', (', '.join(f'{x:g}' for x in e['corrosion_mm']) + r'~\si{mm}') if e['corrosion_mm'] else '0'],
            ['Esfuerzo admisible en frío $S_c$', num(e['Sc_MPa'], 0) + r'~\si{MPa}'],
            ['Esfuerzo admisible en caliente $S_h$', num(e['Sh_MPa'], 0) + r'~\si{MPa}'],
            ['Esfuerzo de fluencia $S_y$', num(e['Sy_MPa'], 0) + r'~\si{MPa}']]
    w('tab_condiciones.tex', table('tab:condiciones', f'Condiciones de diseño y propiedades del modelo --- {nombre}.',
                                   'll', ['Parámetro', 'Valor'], cond))

    geo = [[esc(x['nps'] or '--'), num(x['od_mm'], 3), num(x['pared_mm'], 3)] for x in e['dimensiones']]
    w('tab_geometria.tex', table('tab:geometria', f'Diámetros y espesores de pared modelados --- {nombre}.',
                                 'crr', ['NPS (\\si{in})', r'Diámetro exterior (\si{mm})', r'Espesor (\si{mm})'], geo))

    tipos_r = {}
    for r in e['rigidos']:
        k = r['tipo']
        tipos_r.setdefault(k, []).append(r['peso_N'] or 0.0)
    tees = {}
    for t in e['sif_tees']:
        tees[t['tipo']] = tees.get(t['tipo'], 0) + 1
    comp = [['Longitud total modelada', f"{e['longitud_m']:.1f}" + r'~\si{m}'],
            ['Elementos', str(e['n_elementos'])], ['Codos', str(e['codos'])],
            ['Reductores', str(e['reductores'])]]
    trad = {'Flange Valve': 'Válvulas bridadas', 'Flange Pair': 'Pares de bridas',
            'Flange': 'Bridas', 'Valve': 'Válvulas', 'Unspecified': 'Rígidos sin tipo'}
    for k, ps in sorted(tipos_r.items()):
        pesos = sorted({round(p) for p in ps})
        comp.append([esc(trad.get(k, k)), f"{len(ps)} (peso: " + ', '.join(f'\\num{{{p}}}' for p in pesos) + r'~\si{N})'])
    trad_t = {'Welding Tee': 'Tes soldadas', 'Weldolet': 'Weldolets', 'Sockolet': 'Sockolets',
              'Reinforced': 'Ramales reforzados', 'Unreinforced': 'Ramales sin refuerzo'}
    for k, n in sorted(tees.items()):
        comp.append([esc(trad_t.get(k, k)), str(n)])
    w('tab_componentes.tex', table('tab:componentes', f'Resumen de componentes del modelo --- {nombre}.',
                                   'll', ['Elemento', 'Cantidad'], comp))

    trad_s = {'ANC': 'Anclaje', '+Y': 'Apoyo vertical (+Y)', 'Guide': 'Guía lateral',
              'X': 'Restricción X', 'Y': 'Restricción Y', 'Z': 'Restricción Z', '-Y': 'Restricción −Y',
              'LIM': 'Limitador axial'}
    sop = [[str(r['node']), esc(trad_s.get(r['tipo'], r['tipo'])),
            num(r['gap_mm'], 1) if r['gap_mm'] is not None else '--',
            f"{r['mu']:.2f}" if r['mu'] is not None else '--'] for r in e['restricciones_input']]
    w('tab_soportes.tex', table('tab:soportes', f'Restricciones modeladas --- {nombre}.', 'clrr',
                                ['Nodo', 'Tipo', r'Holgura (\si{mm})', r'$\mu$'], sop, size=r'\footnotesize'))

    for v in d['evals']:
        key = v['tipo'].lower().replace('-', '')
        body = [[str(r['node']), num(r['slp'], 2), num(r['bending'], 2), num(r['torsion'], 2),
                 f"{max(r['sif_i'] or 1, r['sif_o'] or 1):.3f}", num(r['code'], 2), num(r['allow'], 2),
                 f"{r['ratio']:.1f}"] for r in v['rows']]
        w(f'tab_esfuerzos_{key}.tex', table(
            f'tab:esfuerzos-{key}', f"Esfuerzos por nodo, caso {esc(lbl[v['n']])} --- {nombre}.",
            'rrrrrrrr', ['Nodo', r'$S_{LP}$', 'Flexión', 'Torsión', 'SIF máx.', 'Código', 'Admisible',
                         r'Ratio (\%)'], body, size=r'\scriptsize', long=True))
        top = sorted(v['rows'], key=lambda r: -r['ratio'])
        top5, vistos = [], set()
        for r in top:
            if r['node'] in vistos:
                continue
            vistos.add(r['node'])
            top5.append(r)
            if len(top5) == 5:
                break
        body = [[str(i + 1), str(r['node']), num(r['bending'], 2), num(r['code'], 2), num(r['allow'], 2),
                 f"{r['ratio']:.1f}", 'Sí' if r['ratio'] <= 100 else 'No'] for i, r in enumerate(top5)]
        w(f'tab_top5_{key}.tex', table(
            f'tab:top5-{key}', f"Nodos de mayor ratio, caso {esc(lbl[v['n']])} --- {nombre}. Esfuerzos en \\si{{MPa}}.",
            'crrrrrc', ['N.º', 'Nodo', 'Flexión', 'Código', 'Admisible', r'Ratio (\%)', 'Cumple'], body))
    gkey = d['gob']['tipo'].lower().replace('-', '')
    shutil.copy2(A / f'tab_top5_{gkey}.tex', A / 'tab_top5_ratio.tex')
    (A / 'tab_top5_ratio.tex').write_text((A / 'tab_top5_ratio.tex').read_text(encoding='utf-8')
                                         .replace(f'tab:top5-{gkey}', 'tab:top5-ratio'), encoding='utf-8')

    body = []
    for n in sorted(d['displ']):
        rows = d['displ'][n]
        mx = lambda k: max(rows, key=lambda r: abs(r[k]))
        body.append([esc(lbl[n])] + [f"{mx(k)[k]:.2f} ({mx(k)['node']})" for k in ('dx', 'dy', 'dz')])
    w('tab_desplazamientos_max.tex', table(
        'tab:desplaz-max', f'Desplazamientos máximos por caso (valor con signo y nodo) --- {nombre}.',
        'lrrr', ['Caso', r'$DX$ (\si{mm})', r'$DY$ (\si{mm})', r'$DZ$ (\si{mm})'], body))

    for n, rows in sorted(d['restr'].items()):
        body = [[str(r['node']), num(r['fx'], 0), num(r['fy'], 0), num(r['fz'], 0), num(r['mx'], 0),
                 num(r['my'], 0), num(r['mz'], 0), esc(r['type'].replace('Rigid ', ''))] for r in rows]
        w(f'tab_restricciones_c{n}.tex', table(
            f'tab:restricciones-c{n}', f"Cargas en restricciones, caso {esc(lbl[n])} --- {nombre}.",
            'rrrrrrrl', ['Nodo', r'$F_X$ (\si{N})', r'$F_Y$ (\si{N})', r'$F_Z$ (\si{N})',
                         r'$M_X$ (\si{N.m})', r'$M_Y$ (\si{N.m})', r'$M_Z$ (\si{N.m})', 'Tipo'],
            body, size=r'\scriptsize'))


def write_figures(d, A: Path, nombre: str):
    lbl = d['lbl']
    ope = next((n for n in sorted(d['displ']) if 'OPE' in lbl[n] and 'W+T1' in lbl[n]),
               min(d['displ']) if d['displ'] else None)
    if ope is not None:
        rows = d['displ'][ope]
        x = range(len(rows))
        fig, ax = plt.subplots(figsize=(8, 4.2))
        for k, lb in (('dx', 'DX'), ('dy', 'DY'), ('dz', 'DZ')):
            ax.plot(x, [r[k] for r in rows], marker='o', ms=2.5, lw=1.1, label=lb)
        step = max(1, len(rows) // 12)
        ax.set_xticks(list(x)[::step])
        ax.set_xticklabels([str(r['node']) for r in rows][::step], rotation=45, fontsize=7)
        ax.set_xlabel('Nodo (orden del modelo)')
        ax.set_ylabel('Desplazamiento (mm)')
        ax.set_title(f'Desplazamientos, caso {lbl[ope]}', fontsize=10)
        ax.grid(alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(A / 'fig_desplazamientos.png', dpi=300)
        plt.close(fig)
    d['fig_displ_case'] = ope

    fig, ax = plt.subplots(figsize=(8, 4.2))
    colores = {'HYD': '#1f77b4', 'SUS': '#b22222', 'EXP': '#2ca02c'}
    base = max(d['evals'], key=lambda v: len(v['rows']))
    for v in sorted(d['evals'], key=lambda v: v['n']):
        ax.plot(range(len(v['rows'])), [r['ratio'] for r in v['rows']], lw=1.1,
                color=colores.get(v['tipo'].replace('Alt-', ''), None), label=f"Caso {lbl[v['n']]}")
    ax.axhline(100, color='k', ls='--', lw=0.8)
    step = max(1, len(base['rows']) // 12)
    ax.set_xticks(list(range(len(base['rows'])))[::step])
    ax.set_xticklabels([str(r['node']) for r in base['rows']][::step], rotation=45, fontsize=7)
    ax.set_xlabel('Nodo (orden del modelo)')
    ax.set_ylabel('Ratio esfuerzo / admisible (%)')
    ax.set_ylim(0, 105)
    ax.set_title('Ratio de esfuerzo por caso evaluado', fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(A / 'fig_esfuerzos.png', dpi=300)
    plt.close(fig)


def procesar(carpeta: str, ident: str):
    src = SRC / carpeta / carpeta
    outs = sorted(src.glob('*.OUT'))
    if len(outs) != 1:
        sys.exit(f'ERROR: {src} debe tener exactamente un .OUT (tiene {len(outs)})')
    d = extract(outs[0])
    A = OUT_BASE / ident / 'assets'
    A.mkdir(parents=True, exist_ok=True)
    nombre = f'línea {carpeta}'
    write_tables(d, A, nombre)
    write_figures(d, A, nombre)
    imgs = sorted((OUT_BASE / '_imagenes' / ident).glob('img*.png'),
                  key=lambda p: int(re.sub(r'\D', '', p.stem)))
    for p in imgs:
        shutil.copy2(p, A / p.name.replace('img', 'img_'))
    g = d['gob']
    resumen = {
        'id': ident, 'carpeta': carpeta, 'out': str(outs[0].relative_to(ROOT)), 'job': d['job'],
        'version_caesar': d['version'], 'fecha_corrida': d['fecha'], 'codigo': d['codigo'],
        'casos': d['casos'],
        'evaluados': [{k: v[k] for k in ('n', 'tipo', 'comb', 'passed', 'ratio', 'node', 'code', 'allow',
                                         'n_sin_admisible')} | {'n_filas': len(v['rows'])} for v in d['evals']],
        'gobernante': {k: g[k] for k in ('n', 'tipo', 'comb', 'ratio', 'node', 'code', 'allow')},
        'passed_global': all(v['passed'] for v in d['evals']),
        'casos_desplazamiento': sorted(d['displ']), 'caso_fig_desplazamiento': d.get('fig_displ_case'),
        'casos_restricciones': sorted(d['restr']),
        'desplazamiento_max_abs_mm': {str(n): max(max(abs(r[k]) for r in rows) for k in ('dx', 'dy', 'dz'))
                                      for n, rows in d['displ'].items()},
        'carga_max_restriccion': {str(n): max(rows, key=lambda r: math.hypot(r['fx'], r['fy'], r['fz']))
                                  for n, rows in d['restr'].items()},
        'input': d['echo'],
        'imagenes': [p.name.replace('img', 'img_') for p in imgs],
    }
    (A / 'resumen_extraccion.json').write_text(json.dumps(resumen, indent=2, ensure_ascii=False),
                                               encoding='utf-8')
    ev = ' | '.join(f"{v['tipo']} {v['ratio']}%@{v['node']}" for v in sorted(d['evals'], key=lambda v: v['n']))
    print(f"{ident:8s} job='{d['job']}' {ev} -> gobierna {g['tipo']} {g['ratio']}%@{g['node']}"
          f" | L={d['echo'].get('longitud_m')} m | imgs={len(imgs)}")
    return resumen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--carpeta', help='subcarpeta de la carpeta 22, p. ej. "PCF 306"')
    ap.add_argument('--id', help='identificador de salida, p. ej. PCF-306')
    ap.add_argument('--todas', action='store_true')
    a = ap.parse_args()
    if a.todas:
        for c in sorted(p.name for p in SRC.iterdir() if p.is_dir()):
            procesar(c, c.replace(' ', '-'))
    elif a.carpeta:
        procesar(a.carpeta, a.id or a.carpeta.replace(' ', '-'))
    else:
        ap.error('use --carpeta o --todas')


if __name__ == '__main__':
    main()
