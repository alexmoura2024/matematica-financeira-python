N, n, dias = 100_000, 3, 90  # periodos de 30 dias
A = N/(1.02**n) - 900        # racional composto
B = N*(1 - .018*n) - 300     # comercial simples

def brl(v):
    return 'R$ ' + f'{v:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')

for nome, liquido in [('A', A), ('B', B)]:
    custo = N/liquido - 1
    anual = (N/liquido)**(365/dias) - 1
    print(nome, brl(liquido), f'custo={custo:.4%}',
          f'equivalente anual={anual:.4%}')
