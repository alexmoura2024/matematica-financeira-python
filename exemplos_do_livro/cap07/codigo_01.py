from math import expm1, log1p

parcela = 1500.0
n = 12
i = 0.01  # taxa decimal: 1% ao mes
fator = n if i == 0 else -expm1(-n*log1p(i))/i
vp_formula = parcela * fator
vp_soma = sum(parcela/(1+i)**t for t in range(1,n+1))

def moeda(v):
    return "R$ " + f"{v:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")
print("VP formula:", moeda(vp_formula))
print("VP pela soma:", moeda(vp_soma))
assert abs(vp_formula - vp_soma) < 1e-7
