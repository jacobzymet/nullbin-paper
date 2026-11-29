import math
def padme(n):
    e = n.bit_length() - 1; s = e.bit_length(); m = (1 << (e - s)) - 1
    return (n + m) & ~m
def P(n): return 16384 if n <= 16384 else padme(n)
def B(n):
    p = P(n); return 46 + p + 21 * math.ceil(p / 65536)
def ovh(n): return (B(n) - n) / n * 100
peaks = []; floor = []
lim = 104857601
for e in range(14, 27):
    s = e.bit_length(); step = 1 << (e - s)
    k = 1 << e
    while k < (1 << (e + 1)):
        n = k + 1
        if n > lim: break
        if n > 16384: peaks.append((n, ovh(n)))
        k += step
for e in range(14, 27):
    n = 1 << e
    if n <= lim: floor.append((n, ovh(n)))
floor.append((104857600, ovh(104857600)))
# check peak envelope is max over random samples
import random
for _ in range(20000):
    n = random.randint(16385, lim)
    e = n.bit_length() - 1; s = e.bit_length(); step = 1 << (e - s)
    start = ((n - 1) // step) * step + 1
    assert ovh(n) <= ovh(start) + 1e-9 or start <= 16384
print('peaks', len(peaks), 'max', max(p[1] for p in peaks))
print('PEAKS ' + ' '.join('(%d,%.3f)' % p for p in peaks))
print('FLOOR ' + ' '.join('(%d,%.3f)' % p for p in floor))
