# Codigo 13A: valores hipoteticos por acao.
d1, ke, g = 5.0, 0.12, 0.04
assert ke > g > -1
preco = d1 / (ke-g)
print(f'Gordon: R$ {preco:.2f}')
d0, ke2, g_final = 4.0, 0.15, 0.04
dividendos = [d0 * 1.10**t for t in (1,2,3)]
terminal3 = dividendos[-1] * (1+g_final)/(ke2-g_final)
vp_div = sum(d/(1+ke2)**t
             for t,d in enumerate(dividendos,1))
vp_terminal = terminal3/(1+ke2)**3
print(f'DDM em duas fases: R$ {vp_div+vp_terminal:.2f}')
print(f'Terminal no valor: {100*vp_terminal/(vp_div+vp_terminal):.1f}%')
