from math import expm1, log1p

def equivalente(i, origem, destino):
    if i <= -1 or origem <= 0 or destino <= 0:
        raise ValueError("Taxa ou duracao invalida")
    return expm1(log1p(i) * destino / origem)

i_anual = 0.15
mensal = equivalente(i_anual, 12, 1)
recomposta = equivalente(mensal, 1, 12)
j, m = 0.18, 12   # nominal anual; capitalizacoes/ano
anual_efetiva = expm1(m * log1p(j/m))
print(f"Mensal equivalente: {mensal:.4%}")
print(f"Conferencia anual: {recomposta:.4%}")
print(f"18% nominais -> {anual_efetiva:.4%} a.a.")
