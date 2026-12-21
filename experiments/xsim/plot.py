"""在报告仓库执行 python experiments/xsim/plot.py 数据目录。读取原始 VCD，导出逐拍图和可下载采样。"""
import csv
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from trace import sample

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'diagrams'))
from build import render

# 采样名、版本/程序、首拍、拍数。十六进制信号后缀指定显示的位数。
panels = [
    ('dep','original/dep',50,9,'ex_valid ex_pc:8 load_use id_advance d_hit a:8 b:8 wb_valid wb_rd:d wb_value:8'),
    ('branch','original/control',4119,8,'ex_valid ex_pc:8 predicted_pc:8 ex_target:8 branch taken ex_redirect i_va:8'),
    ('jalr','original/jalr',5185,8,'ex_valid ex_pc:8 predicted_pc:8 ex_target:8 jalr ex_redirect i_va:8'),
    ('cache','original/cache',76,9,'d_req d_va:8 d_write wb_ack d_fill d_hit d_done mem_ready'),
    ('data','original/data',77,8,'i_req i_hit d_req d_va:8 d_hit d_done d_read:8 wb_req'),
    ('vga','original/vga',64,10,'vga_cs wb_addr:8 wb_we wb_sel:1 wb_data:8 vga_ack wb_read:8'),
    ('old','original/smoke',73,9,'ex_valid ex_pc:8 wb_valid wb_rd:d wb_value:8 a:8 result:8 ex_redirect'),
    ('new','comb/smoke',73,9,'ex_valid ex_pc:8 wb_valid wb_rd:d wb_value:8 a:8 result:8 ex_redirect'),
    ('bits','comb/smoke',100,8,'ex_valid ex_insn:8 a:8 b:8 result:8 wb_valid wb_rd:d wb_value:8'),
    ('mul','comb/zmmul',119,11,'ex_valid ex_pc:8 a:8 b:8 result:8 wb_valid wb_value:8'),
    ('div','comb/zmmul',167,9,'ex_valid mem_pc:8 trap trap_cause:8 mem_redirect redirect_pc:8 i_va:8 i_done'),
    ('perf','comb/perf',59,8,'branch taken ex_redirect branches:d misses:d'),
    ('tlb','comb/tlb',193,12,'d_req d_va:8 da:8 dwalk pte_ok tlb_hit wb_ack d_done d_read:8'),
    ('timer','comb/timer',4114,9,'d_req d_va:8 d_done d_read:8 ex_valid a:8 b:8 ex_redirect'),
    ('irq','comb/irq',7542,8,'external_irq trap trap_cause:8 retire mem_redirect redirect_pc:8 i_va:8'),
    ('gpio','comb/gpio',524285,8,'keys:1 pressed:1 pending:1 gpio_irq trap trap_cause:8'),
    ('clear','comb/gpio',524335,8,'pending:1 clear:1 gpio_irq display:2 wb_we wb_ack'),
    ('dual','comb/overlap',741,10,'start_core dma_busy dma_req dma_ack core_busy tmul l0c_wen'),
    ('store','comb/overlap',1259,11,'tmul l0c_wen sync_advance start_dma dma_busy dma_we dma_write_valid dma_write_addr:8'),
]


def timing(window, fields):
    lines = [r"""\documentclass[border=6pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{lmodern,tikz-timing}
\usepackage[strings]{underscore}
\begin{document}
\begin{tikztimingtable}[timing/xunit=27pt,timing/yunit=11pt,timing/d/text/.style={font=\ttfamily\small}]"""]
    for spec in ['cycle:d', *fields.split()]:
        key, _, width = spec.partition(':')
        cells = []
        for item in window:
            v = item[key]
            if v is None:
                cell = '2U'
            elif not width:
                cell = ('2L','2H')[v]
            else:
                cell = '2D{' + (str(v) if width=='d' else f'{v:0{width}X}') + '}'
            cells.append(cell)
        lines.append(r'\texttt{' + key + '} & ' + ' '.join(cells) + r' \\')
    return '\n'.join(lines)+r"""
\extracode
\tablegrid[black!12]
\end{tikztimingtable}
\end{document}"""


def main(path):
    files = sorted({s for _,s,*_ in panels})
    with ZipFile(root/'docs/measurements/xsim-vcd.zip','w',ZIP_DEFLATED) as z:
        for s in files:
            z.write(path/(s+'.vcd'), s+'.vcd')
    with tempfile.TemporaryDirectory() as work, (root/'docs/measurements/xsim.csv').open(
            'w', newline='',encoding='utf8') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['figure','source','cycle','edge_ps','signal','value_decimal'])
        for label,source,start,count,fields in panels:
            rows = [x for x in sample(path/(source+'.vcd')) if start <= x['cycle'] < start+count]
            assert len(rows) == count
            for row in rows:
                assert row['ps']==212500+row['cycle']*25000
                for name in fields.split():
                    key = name.partition(':')[0]
                    value = row[key]
                    writer.writerow([label,source,row['cycle'],row['ps'],key,'X/Z' if value is None else value])
            render(Path(work), 'xs-'+label, timing(rows,fields))


if __name__=='__main__':
    main(Path(sys.argv[1]))
