from plataforma_financeira.cap06 import (
    deflacionar_serie, exportar_csv, grafico_poder_compra,
    formato_brl)

receitas = [100000, 108000, 116000]
indices = [100, 105, 112]  # mesma data de cada receita
linhas = deflacionar_serie(receitas, indices)
for linha in linhas:
    print(linha['periodo'],
          formato_brl(linha['valor_real']))
exportar_csv(linhas, 'receitas_reais_cap06.csv')
fig, ax = grafico_poder_compra(
    linhas, 'receitas_reais_cap06.png')
