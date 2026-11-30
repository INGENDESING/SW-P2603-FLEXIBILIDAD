"""Genera dashboard/_data/transmittal.json y copia los PDF de los informes a
dashboard/assets/informes/ para la página dashboard/transmittal.html.

Fuente de metadatos (única): config/datos_proyecto.tex de cada informe en
`informes/SIM-*/` y `informes D.Gomez/<ID>/`. Agrupación por \\firmaElaboro;
cada grupo es un transmittal (TR-001 = J.ARBOLEDA, TR-002 = D.GOMEZ).
Resultados: lineas.json (informes SIM) o assets/resumen_extraccion.json
(informes D. Gómez). Páginas: pdfinfo.

Uso:  python scripts/generar_transmittal.py
"""
import json
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DASH = ROOT / 'dashboard'
OUT_PDF = DASH / 'assets' / 'informes'
GRUPOS = [  # orden y número de transmittal por autor (aprobado por el usuario 2026-11-30)
    {'transmittal': 'TR-001', 'elaboro': 'J.ARBOLEDA', 'carpeta': ROOT / 'informes',
     'descripcion': 'Informes de análisis de flexibilidad elaborados por J. Arboleda',
     'correo': 'proyectos2@dmlsas.com'},
    {'transmittal': 'TR-002', 'elaboro': 'D.GOMEZ', 'carpeta': ROOT / 'informes D.Gomez',
     'descripcion': 'Informes de análisis de flexibilidad elaborados por D. Gómez',
     'correo': 'david.gomez@dmlsas.com'},
]
ACENTOS = {"\\'{a}": 'á', "\\'{e}": 'é', "\\'{i}": 'í', "\\'{o}": 'ó', "\\'{u}": 'ú',
           "\\'{A}": 'Á', "\\'{E}": 'É', "\\'{I}": 'Í', "\\'{O}": 'Ó', "\\'{U}": 'Ú',
           "\\~{n}": 'ñ', "\\~{N}": 'Ñ', "\\'a": 'á', "\\'e": 'é', "\\'i": 'í', "\\'o": 'ó',
           "\\'u": 'ú', '\\%': '%', '---': '—', '--': '–'}


def latex_txt(s: str) -> str:
    for k, v in ACENTOS.items():
        s = s.replace(k, v)
    return re.sub(r'[{}]', '', s).strip()


def macros(tex: Path) -> dict:
    out = {}
    for m in re.finditer(r'\\newcommand\{\\(\w+)\}\{(.*)\}\s*$', tex.read_text(encoding='utf-8'), re.M):
        out[m.group(1)] = m.group(2)
    return out


def fecha(v: str):
    return v if re.fullmatch(r'\d{2}/\d{2}/\d{4}', v or '') else None


def paginas(pdf: Path):
    try:
        r = subprocess.run(['pdfinfo', str(pdf)], capture_output=True, text=True, timeout=30)
        m = re.search(r'Pages:\s+(\d+)', r.stdout)
        return int(m.group(1)) if m else None
    except (OSError, subprocess.SubprocessError):
        return None


def resultado_sim(ident: str, lineas: dict):
    c = (lineas.get(ident) or {}).get('compliance') or {}
    if 'max_ratio_pct' not in c:
        return None
    caso = re.search(r'\(([\w-]+)\)', c.get('loadcase', ''))
    return {'cumple': c.get('passed'), 'ratio_pct': c['max_ratio_pct'], 'nodo': c.get('max_node'),
            'caso': caso.group(1) if caso else c.get('loadcase')}


def resultado_dg(carpeta: Path):
    p = carpeta / 'assets' / 'resumen_extraccion.json'
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding='utf-8'))
    g = d['gobernante']
    return {'cumple': d['passed_global'], 'ratio_pct': g['ratio'], 'nodo': g['node'], 'caso': g['tipo'],
            'codigo_norma': d.get('codigo', '').split(' (')[0]}


def main():
    lineas = {l['id']: l for l in json.loads((DASH / '_data' / 'lineas.json').read_text(encoding='utf-8'))['lineas']}
    OUT_PDF.mkdir(parents=True, exist_ok=True)
    grupos = []
    for g in GRUPOS:
        docs = []
        for cfg in sorted(g['carpeta'].glob('*/config/datos_proyecto.tex')):
            carpeta = cfg.parent.parent
            m = macros(cfg)
            if m.get('firmaElaboro') != g['elaboro']:
                continue
            code = m['documentcode']
            pdf = carpeta / f'{code}.pdf'
            if not pdf.exists():
                print(f'  AVISO: sin PDF {pdf}')
                continue
            shutil.copy2(pdf, OUT_PDF / pdf.name)
            res = resultado_sim(carpeta.name, lineas) if g['elaboro'] == 'J.ARBOLEDA' else resultado_dg(carpeta)
            docs.append({
                'codigo': code, 'consecutivo': int(code.rsplit('-', 1)[1]), 'linea': carpeta.name.replace('-', ' ') if g['elaboro'] == 'D.GOMEZ' else carpeta.name,
                'titulo': latex_txt(m.get('projecttitle', '')), 'revision': 'R' + m.get('docRevision', '0'),
                'elaboro': m.get('firmaElaboro'), 'fecha_elaboro': fecha(m.get('fechaElaboro')),
                'reviso': m.get('firmaReviso'), 'fecha_reviso': fecha(m.get('fechaReviso')),
                'aprobo': m.get('firmaAprobo'), 'fecha_aprobo': fecha(m.get('fechaAprobo')),
                'paginas': paginas(pdf), 'tamano_mb': round(pdf.stat().st_size / 1e6, 2),
                'pdf': f'assets/informes/{pdf.name}', 'resultado': res,
            })
        docs.sort(key=lambda x: x['consecutivo'])
        grupos.append({'transmittal': g['transmittal'], 'elaboro': g['elaboro'], 'descripcion': g['descripcion'],
                       'correo': g.get('correo'),
                       'rango': f"DOCS-{docs[0]['consecutivo']} a DOCS-{docs[-1]['consecutivo']}" if docs else '',
                       'total': len(docs), 'paginas_total': sum(d['paginas'] or 0 for d in docs),
                       'documentos': docs})
        print(f"{g['transmittal']} {g['elaboro']}: {len(docs)} informes ({grupos[-1]['rango']})")
    out = {'proyecto': 'P2603 SW-K60', 'cliente': 'Smurfit Westrock', 'consultora': 'DML Ingenieros Consultores',
           'generado': date.today().strftime('%d/%m/%Y'), 'grupos': grupos}
    (DASH / '_data' / 'transmittal.json').write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding='utf-8')
    vigentes = {d['pdf'].rsplit('/', 1)[1] for g in grupos for d in g['documentos']}
    for f in OUT_PDF.glob('*.pdf'):
        if f.name not in vigentes:
            f.unlink()
            print(f'  eliminado PDF obsoleto: {f.name}')


if __name__ == '__main__':
    main()
