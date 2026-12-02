from plataforma_financeira.cap05 import (
    comparar_propostas, exportar_comparacao_csv,
    grafico_propostas, formato_brl)

base = dict(nominal=100000, periodos=3, dias=90)
A = dict(base, nome='A', metodo='racional_composto',
         taxa=.02, tarifa=900)
B = dict(base, nome='B', metodo='comercial_simples',
         taxa=.018, tarifa=300)
ordem = comparar_propostas([A, B])
for p in ordem:
    print(p['nome'], formato_brl(p['liquido']))
exportar_comparacao_csv(ordem, 'comparacao_cap05.csv')
fig, ax = grafico_propostas(ordem, 'comparacao_cap05.png')
