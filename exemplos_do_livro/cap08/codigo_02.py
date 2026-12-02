# Codigo 8A: confira SAC e Price sem pacotes externos
from math import expm1, log1p
L, i, n = 120000.0, 0.01, 24
p_price = L*i/(-expm1(-n*log1p(i)))
j_sac = i*L*(n+1)/2
j_price = n*p_price-L

def moeda(x):
    return 'R$ '+f'{x:,.2f}'.replace(',', '#').replace('.', ',').replace('#', '.')
print('Primeira prestacao SAC:', moeda(L/n+i*L))
print('Prestacao Price:', moeda(p_price))
print('Juros SAC:', moeda(j_sac))
print('Juros Price:', moeda(j_price))
assert j_price > j_sac
