"""检查两组 VCD 的关键事件。参数是含 original 与 comb 的目录。"""
import sys
from pathlib import Path
from trace import sample

base = Path(sys.argv[1])
def wave(name):
    path = base/(name+'.vcd')
    ts = {r['cycle']: r for r in sample(path)}
    assert ts and all(d['ps'] == 212500+25000*t for t,d in ts.items())
    return ts


def tx(ts):
    return bytes(d['wb_data'] & 255 for d in ts.values() if d['wb_ack'] and
                 d['wb_we'] and d['wb_addr'] == 0x10000000)


orig, comb = wave('original/smoke'),wave('comb/smoke')
assert tx(orig) == b'F' and tx(comb) == b'B'
assert orig[75]['wb_value'] == comb[75]['wb_value'] == 1
assert orig[77]['a'] == 0 and comb[77]['a'] == 1
print('smoke: original F, comb B')
p = wave('original/dep')
assert p[51]['load_use'] and not p[52]['ex_valid'] and p[52]['d_hit']
assert (p[55]['a'],p[55]['b']) == (4,2) and p[58]['wb_value']==8 and tx(p)==b'D'
p = wave('original/control')
assert sum(d['branch']==1 for d in p.values())==1025
assert [t for t,d in p.items() if d['ex_redirect']] == [13,4122]
p = wave('original/jalr')
assert [t for t,d in p.items() if d['jalr'] and d['ex_redirect']] == [25,37,5188]
assert sum(d['jalr']==1 for t,d in p.items() if t<5188)==2048
p=wave('original/cache')
assert p[81]['d_fill'] and p[82]['d_hit'] and p[82]['d_done']
p=wave('original/data')
assert [p[t]['d_read'] for t in range(79,83)]==[1,2,3,4]
assert all(p[t]['i_hit'] and p[t]['d_hit'] and not p[t]['wb_req'] for t in range(79,83))
p=wave('original/vga')
assert p[65]['wb_sel']==12 and p[72]['wb_read']==0xbcde9a78 and p[72]['vga_ack']
print('original: dependency, BHT, BTB, caches and VGA windows OK')
for name,expected in [('zmmul',b'Z'),('gpio',b'G'),('perf',b'P'),('timer',b'T'),('irq',b'I')]:
    assert tx(wave('comb/'+name))==expected, name
p=wave('comb/tlb')
assert p[195]['pte_ok'] and p[199]['pte_ok'] and p[203]['d_done'] and p[203]['d_read']==3
p=wave('comb/overlap')
assert tx(p)==b'P' and tx(wave('original/overlap'))==b'F'
assert sum(t['dma_write_valid'] for t in p.values())==512
assert not any(t['dma_write_valid'] and t['tmul'] for t in p.values())
assert sum(t['tmul'] and t['dma_busy'] for t in p.values())==80
assert p[513]['d_va']==p[3460]['d_va']==0x80000620
assert p[513]['d_read']==0 and p[3460]['d_read']==16 and not p[3460]['d_hit']
assert [d['d_read'] for t,d in p.items() if t>3440 and d['d_req'] and
        not d['d_write'] and d['d_done']] == [16]*512
print('comb: Zmmul, GPIO, counters, timer, IRQ, TLB and 512 DMA results OK')
