"""Read XSim's 1 ps VCD. Sample immediately before each active clock edge."""
from pathlib import Path


def sample(path):
    signals, values = {}, {}
    now = 0
    with Path(path).open(encoding='ascii') as f:
        for line in f:
            line = line.strip()
            if line.startswith('$var'):
                _, _, _, key, name, *_ = line.split()
                signals[key] = name
            elif line.startswith('#'):
                now = int(line[1:])
                if now >= 212500 and (now - 212500) % 25000 == 0:
                    if not values.get('rst', 1):
                        assert values.get('clk') == 0, now
                        yield {**values, 'ps': now}
            elif line and line[0] in 'bB01xXzZ':
                if line[0] in 'bB':
                    bits, key = line[1:].split()
                else:
                    bits, key = line[0], line[1:]
                if key in signals:
                    values[signals[key]] = None if set(bits) - {'0', '1'} else int(bits, 2)


def rows(name):
    return list(sample(name + '.vcd'))
