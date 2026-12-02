# Codigo 10A: autonomo, para Colab (fluxo quadratico)
from math import sqrt
fc = [-100.0, 230.0, -132.0]  # milhares de R$
a, b, c = fc[2], fc[1], fc[0]
delta = b*b - 4*a*c
taxas = []
if delta < 0:
    print('Nenhuma raiz real neste caso.')
else:
    xs = [(-b + s*sqrt(delta))/(2*a) for s in (-1,1)]
    taxas = sorted(1/x - 1 for x in xs if x > 0)
    for r in taxas:
        vpl = sum(v/(1+r)**t for t,v in enumerate(fc))
        print(f'TIR: {r:.2%}; residuo: {vpl:.9f} mil')
assert len(taxas) == 2
