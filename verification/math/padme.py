import math
def padme(n):
    if n<=1: return n
    e=n.bit_length()-1; s=e.bit_length()
    z=e-s; m=(1<<z)-1
    return (n+m)&~m
def P(n,m=16384): return m if n<=m else padme(n)
def B(n):
    p=P(n); return 46+p+21*math.ceil(p/65536)
for n in [0,16384,16385,32768,32769,65536,65537,131072,131073,1000000,1048577,104857600,104857601,262144,262145,524288,524289,1048576,4194304,4194305,16777216,16777217,67108864,67108865]:
    p=P(n); b=B(n); fr=math.ceil(p/65536)
    print(n,p,fr,b, "%.3f"%((b-n)/n*100) if n else "-", "padme %.3f"%((p-n)/n*100) if n else "")
# count distinct padded sizes up to limits
def distinct(limit):
    S=set()
    # enumerate padme outputs: for each e
    S.add(16384)
    for e in range(14,40):
        s=e.bit_length(); step=1<<(e-s)
        lo=(1<<e); hi=(1<<(e+1))-1
        v=lo
        # outputs in (2^e, 2^(e+1)] range: multiples of step  > max(lo,16384)
        k=lo
        while k<=hi:
            if k>16384 and k<=limit: S.add(k)
            k+=step
        if lo>limit: break
    # also 2^(e+1) covered next e
    return S
S=distinct(100*2**20); print("<=100MiB stream sizes",len(S))
# within wire limit 100MiB: blob<=100MiB
W=[p for p in S if 46+p+21*math.ceil(p/65536)<=100*2**20]; print("blob<=100MiB",len(W), max(W)/2**20, B(max(W)))
S2=distinct(2**31); print("<=2GiB streams",len(S2))
W2=[p for p in S2 if 46+p+21*math.ceil(p/65536)<=2**31]; print("blob<=2GiB",len(W2),max(W2)/2**20,B(max(W2)))
print(math.log2(371),math.log2(370),math.log2(512))
