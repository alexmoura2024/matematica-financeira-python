# Codigo 12A: independente de arquivos externos.
# Taxas anuais efetivas em decimal; prazos em anos.
fluxos = [70.0, 70.0, 1070.0]
prazos = [1.0, 2.0, 3.0]
spot = [0.09, 0.10, 0.11]
ytm = 0.11
preco_plano = sum(c / (1+ytm)**t
                  for c, t in zip(fluxos, prazos))
preco_curva = sum(c / (1+s)**t
                  for c, s, t in zip(fluxos,spot,prazos))
print(f'YTM: R$ {preco_plano:.2f}')
print(f'Spot: R$ {preco_curva:.2f}')
assert preco_curva > preco_plano
