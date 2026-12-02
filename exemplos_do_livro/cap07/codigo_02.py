from plataforma_financeira.cap07 import (
    resumo_uniforme, exportar_csv, grafico_cronograma,
    brl, taxa_implicita_uniforme)
import matplotlib.pyplot as plt

r = resumo_uniforme(1500, 12, .01,
                    modalidade='postecipada')
print('Valor presente:', brl(r['vp']))
print('Soma nominal:', brl(r['soma_nominal']))
print('Conferencia:', abs(r['vp']-r['vp_formula']))
exportar_csv(r['linhas'], 'serie_cap07.csv')
fig, _ = grafico_cronograma(r['linhas'], 'serie_cap07.png')
plt.close(fig)
i = taxa_implicita_uniforme(12000, 1150, 12)
print('Taxa mensal implicita:', f'{100*i:.4f}%')
