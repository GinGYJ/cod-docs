"""重新核对 197 号板的原始记录。参数为从项目导出的实板验证目录。"""
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

board = Path(sys.argv[1]).resolve()
raw = board / 'raw'


def table(name):
    with (board/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def uart(name):
    return (raw/(name+'.uart')).read_text(encoding='utf-8').strip()


def check():
    files = table('images.csv')
    assert len(files) == 31
    for entry in files:
        data = (board/'images'/entry['file']).read_bytes()
        assert len(data) == int(entry['bytes'])
        assert hashlib.sha256(data).hexdigest() == entry['sha256']
    print('bitstream + 30 binaries: hashes OK')
    for entry in table('probes.csv'):
        text = uart('timed-'+entry['target'])
        assert text == entry['uart']
        assert text.split()[-1] == entry['board_cycles'] == entry['rtl_cycles']
    for entry in table('cpu-long.csv'):
        p = entry['program']
        assert uart('full-'+p) == p+' '+entry['board_body_cycles']
        assert (raw/(p+'.uart')).read_bytes().endswith(bytes.fromhex(entry['monitor_markers']))
    for name, expected in dict(smoke='B', irq='?I', timer='T', vm='V', zmmul='Z',
                              perf='P', gpio='F', npu_mmio='N', lab5='done!').items():
        assert uart(name) == expected
    assert uart('gpio-verified') == '?BG'
    assert (raw/'lab5-read.bin').read_bytes() == bytes.fromhex('BA 13 00 00')
    print('CPU, GPIO and VGA timing: OK')
    rows = table('npu.csv')
    for name in ('npu','large','course'):
        text = uart(name)
        assert text == (board/'rtl'/(name+'.txt')).read_text(encoding='utf8').strip()
        assert text.endswith('NPU PASS')
        entries = [line.strip('|').split('|') for line in text.splitlines()
                   if re.search(r'\d+x\d+x\d+', line)]
        for group, entry in zip(entries, (r for r in rows if r['image']==name), strict=True):
            cells = [s.strip().split()[0].rstrip('%') for s in group]
            assert cells[0] == entry['driver'] and cells[1] == 'x'.join(entry[k] for k in 'MNK')
            for value, column in zip(cells[2:], ('cycles_avg_3_to_5','time_us','MOPS','utilization_percent'), strict=True):
                assert float(value) == float(entry[column])
    assert sum(int(r['rounds']) for r in rows) == 145
    assert re.findall(r'round (\d+) cycles (\d+) (OK)', uart('course')) == [
        (r['round'],r['cycles'],r['check']) for r in table('course.csv')]
    print('NPU: 29 records, 145 rounds, 3 UART logs match RTL')
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        shutil.copytree(raw,tmp/'raw')
        (tmp/'video_check').mkdir()
        tool = tmp/'video_check/check.py'
        shutil.copyfile(board/'video_check/check.py',tool)
        subprocess.run([sys.executable, str(tool),str(board/'rtl')],check=True)
        with (tool.parent/'video.csv').open() as f:
            actual = list(csv.DictReader(f))
        assert len(actual) == 5 and all(row['board_palette_match']=='256' for row in actual)
        with (tool.parent/'gpio.csv').open() as f:
            gpio = list(csv.DictReader(f))
        assert [row['display_hex'] for row in gpio[:3]] == ['34','34','05']
        assert all(row['led_hex']=='1278' for row in gpio[:3])
    assert not any(json.loads((raw/'first-gpio.json').read_text())['dip_switches'])
    print('GPIO panel and VGA: 1280/1280 cells')


if __name__ == '__main__':
    check()
