"""从 RTL 采样及 TikZ 源文件编译报告插图。依赖 TeX Live 和 Poppler。"""
import csv
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'docs' / 'measurements'
FIG = ROOT / 'docs' / 'fig'
STAGES = ('main', 'prefetch', 'parallel', 'drain', 'store')
# 后缀表示保留的十六进制位数。PC 的高位相同，仅显示低字节。
WAVES = {
    'forward': ('dep', 't idv idpc:2 exv expc:2 memv mempc:2 ldu ida ready a:8 b:8 wb rd val:8'),
    'cache': ('cache_probe', 't dl addr:8 dc req wd ack dod ready wb val:8'),
    'bits': ('smoke', 't exv expc:2 ev:8 a:8 b:8 exr:8 wb rd val:8'),
    'counter': ('perf', 't ii iok ic req ack c4 c5 c0 c1'),
    'irq': ('irq', 't ix it memv mempc:2 trap cause:8 ret mr red:8 ii ip:8 iok'),
    'trap': ('zmmul', 't idv idpc:2 exv expc:2 memv mempc:2 trap cause:8 mr red:8 out ds ii ip:8 iok'),
    'tlb': ('tlb_probe', 't dl addr:8 hit tlb dwalk req wa:8 ack fill dod ready'),
}


def table(name):
    with (DATA / name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def timing(program, columns):
    rows = [r for r in table('rtl-wave.csv') if r['program'] == program]
    assert all(int(b['t']) == int(a['t']) + 1 for a, b in zip(rows, rows[1:]))
    labels = {r['column']: r['source'].split('.')[-1] for r in table('rtl-signals.csv')}
    labels.update(idpc='id.pc', idv='id.valid', expc='ex.pc', exv='ex.valid', mempc='mem.pc',
                  memv='mem.valid', rds='ex.dec.rd', ev='ex.insn', hit='dtlb.hit')
    lines = [r"""\documentclass[border=6pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{lmodern,tikz-timing}
\usepackage[strings]{underscore}
\begin{document}
\begin{tikztimingtable}[timing/xunit=27pt,timing/yunit=11pt,timing/d/text/.style={font=\ttfamily\small}]"""]
    for spec in columns.split():
        key, _, width = spec.partition(':')
        label = labels[key] + ('[7:0]' if width == '2' else '')
        cells = []
        for row in rows:
            value = int(row[key])
            if width:
                value = format(value, '08X')[-int(width):]
            elif key not in ('t', 'rd', 'c4', 'c5', 'c0', 'c1'):
                cells.append(('2L', '2H')[value])
                continue
            cells.append('2D{' + str(value) + '}')
        lines.append(r'\texttt{' + label + '} & ' + ' '.join(cells) + r' \\')
    lines.append(r"""\extracode
\tablegrid[black!12]
\end{tikztimingtable}
\end{document}""")
    return '\n'.join(lines)


def timeline():
    lines = [r"""\documentclass[border=7pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{lmodern,tikz}
\begin{document}
\begin{tikzpicture}[x=3pt,y=-1pt, font=\sffamily]
\definecolor{LOAD}{HTML}{BC591F}
\definecolor{STORE}{HTML}{5F5F67}
\definecolor{TMUL}{HTML}{254599}
\definecolor{LD}{HTML}{7184B3}
\foreach \t in {0,20,...,180}{
  \draw[black!25] (\t,6)--(\t,132);
  \node[above] at (\t,6) {\t};
}
\node[anchor=east] at (-2.4,-1) {cycles ($\times10^3$)};
\foreach \x/\c/\label in {16/LOAD/LOAD,65/LD/LDTILE,112/TMUL/TMUL,156/STORE/STORE\_C}{
  \fill[\c] (\x,146) rectangle ++(4.4,9);
  \node[right] at (\x+6,150.5) {\label};
}"""]
    for variant, base in [('single', 17), ('dual', 86)]:
        for lane, name in enumerate(('DMA', 'Core')):
            y = base + lane * 21
            lines.append(fr'\node[left] at (0,{y+6}) {{{variant} / {name}}};')
        blocks = {'LOAD': [], 'STORE': [], 'LD': [], 'TMUL': []}
        for row in table('rtl-'+variant+'.csv'):
            op = {'STORE_C':'STORE', 'b_ld_en':'LD'}.get(row['activity'], row['activity'])
            start, stop = int(row['begin_inclusive'])/1000, int(row['end_exclusive'])/1000
            y = base if row['unit'] == 'dma' else base + 21
            blocks[op].append(f'({start},{y}) rectangle ({stop},{y+12})')
        for op, items in blocks.items():
            for offset in range(0, len(items), 40):
                lines.append(fr'\fill[{op}] ' + ' '.join(items[offset:offset+40]) + ';')
    return '\n'.join(lines) + r'\end{tikzpicture}\end{document}'


def render(work, name, source, export_pdf=False):
    (work / (name+'.tex')).write_text(source, encoding='utf-8')
    latex = subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', name+'.tex'],
                           cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if latex.returncode:
        raise RuntimeError(latex.stdout[-1800:].decode(errors='replace'))
    subprocess.run(['pdftocairo', '-svg', name+'.pdf', name+'.svg'], cwd=work, check=True)
    shutil.copyfile(work / (name+'.svg'), FIG / (name+'.svg'))
    if export_pdf:
        shutil.copyfile(work / (name+'.pdf'), FIG / (name+'.pdf'))
    print(name, flush=True)


def main():
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        for path in sorted((ROOT/'diagrams').glob('*.tex')):
            source = path.read_text(encoding='utf-8')
            if path.stem == 'soc':
                for i, phase in enumerate(STAGES):
                    render(work, 'soc-'+phase, source.replace(r'\def\phase{0}', r'\def\phase{'+str(i)+'}'))
            else:
                render(work, path.stem, source, path.stem == 'cpu')
        for name, spec in WAVES.items():
            render(work, name, timing(*spec))
        render(work, 'timeline', timeline())


if __name__ == '__main__':
    main()
