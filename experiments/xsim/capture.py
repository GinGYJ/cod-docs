"""在 cpu-final 导出的工程副本中运行。将本目录文件放到工程根目录。"""
from pathlib import Path
import sys
import shutil
import subprocess

root = Path('thinpad_top.srcs/sources_1/new')
report = Path('report/第22组_计算机组成原理大实验报告')
images = report / '实板验证/images'
# 实板镜像名、复位释放后开始记录的拍号、采样拍数
tests = {
    'dep': ('dep', 0, 112),
    'control': ('timed-control_probe', 0, 4160),
    'data': ('timed-data_probe', 0, 350),
    'jalr': ('timed-jalr_probe', 0, 5240),
    'cache': ('timed-cache_probe', 0, 180),
    'zmmul': ('zmmul', 0, 260),
    'vga': ('timed-vga', 0, 180),
    'tlb': ('timed-tlb_probe', 0, 340),
    'smoke': ('smoke', 0, 1200),
    'perf': ('perf', 0, 380),
    'timer': ('timer', 3990, 300),
    'irq': ('irq', 6890, 950),
    'gpio': ('gpio', 524270, 320),
    'overlap': ('overlap', 0, 12000),
}


def run(*args):
    subprocess.run([shutil.which(args[0]) or args[0], *map(str, args[1:])], check=True)


def compile_soc(explicit_reads=False):
    sources = [root/x for x in ('cpu/rv_decode.sv','cpu/rv_types.sv','npu/npu_types.sv')]
    for part in ['cpu','peripherals','npu']:
        sources.extend(f for f in sorted((root/part).glob('*.sv')) if f not in sources)
    sources.extend(root/x for x in ['lab3/sram_controller.sv','lab4/uart_controller.sv','async.v','vga.v'])
    if explicit_reads:
        original = root/'cpu/rv_wb.sv'
        text = original.read_text(encoding='utf8')
        a, b = text.index('    assign read_a'), text.index('endmodule')
        replacement = """    always_comb begin
        read_a = read_reg(rs1);
        read_b = read_reg(rs2);
    end
"""
        copy = Path('rv_wb_comb.sv')
        copy.write_text(text[:a]+replacement+text[b:], encoding='utf8')
        sources[sources.index(original)] = copy
    run('xvlog', '-relax', '-sv', *sources, 'sim/sim_top.sv', 'report_tb.sv')
    run('xelab', '-debug', 'typical', '-timescale', '1ns/1ps', 'report_tb', '-s', 'pipe')


def capture(name, original=False):
    binary, start, cycles = tests[name]
    if original:
        start, cycles = {
            'smoke': (0, 200), 'perf': (0, 165), 'timer': (0, 1200),
            'irq': (6890, 750), 'gpio': (524270, 150),
        }.get(name, (start, cycles))
    if name in ('dep', 'overlap'):
        path = Path('overlap.S') if name == 'overlap' else report/'补充实验/dep.S'
        run('riscv64-unknown-elf-as','-march=rv32im','-mabi=ilp32',path,'-o',name+'.o')
        run('riscv64-unknown-elf-ld','-m','elf32lriscv','-T','software/link.ld',name+'.o','-o',name+'.elf')
        run('riscv64-unknown-elf-objcopy','-O','binary',name+'.elf',name+'.bin')
        image = Path(name+'.bin')
    else:
        image = images/(binary+'.bin')
    run(sys.executable, 'sim/to_hex.py', image, name+'.hex')
    Path('opts.txt').write_text(f'-testplusarg image={name}.hex\n-testplusarg {name}\n',encoding='ascii')
    with Path('capture.tcl').open('w', encoding='ascii') as script:
        if start:
            print(f'run {200+25*start} ns', file=script)
        print('set signals [get_objects /report_tb/*]\nlog_wave $signals', file=script)
        print(f'open_vcd {name}.vcd\nlog_vcd $signals', file=script)
        print(f'run {cycles*25+(0 if start else 200)} ns\nclose_vcd\nquit', file=script)
    run('xsim','pipe','-f','opts.txt','-wdb',name+'.wdb','-tclbatch','capture.tcl','-log',name+'.log')
    log = Path(name+'.log').read_text(errors='replace')
    assert '## close_vcd' in log and 'Fatal:' not in log and 'ERROR:' not in log, name
    print('Captured',name,flush=True)


if __name__ == '__main__':
    keys = sys.argv[1:]
    mode = keys.pop(0) if keys and keys[0] in ('--original','--comb') else '--original'
    compile_soc(mode == '--comb')
    out = Path(mode[2:])
    out.mkdir(exist_ok=True)
    for key in keys or tests:
        capture(key, mode == '--original')
        for ext in ('.vcd','.wdb','.log'):
            shutil.copyfile(key+ext,out/(key+ext))
